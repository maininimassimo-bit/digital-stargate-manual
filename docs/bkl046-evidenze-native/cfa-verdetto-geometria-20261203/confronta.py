import argparse
import hashlib
import io
import json
from pathlib import Path
import sys
import zipfile


ARCHIVE_SHA = "47f566e4b227e8b1ef1fca6d98840567a5688aefa31de215a431bbc13b9c34d6"
AXES = ("transpose","flip_x","flip_y","sx","sy")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read_spec(package):
    raw = package.read_bytes()
    if sha(raw)!=ARCHIVE_SHA:
        raise ValueError("GEOMETRY_ARCHIVE_CHANGED")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        return json.loads(archive.read("geometry.json"))


def pixels(np, fits, raw, points):
    with fits.open(io.BytesIO(raw),memmap=False) as doc:
        doc.verify("exception")
        if len(doc)!=1 or doc[0].header["BITPIX"] not in (-32,-64) or doc[0].data.shape!=(3,32,32):
            raise ValueError("INVALID_FITS_GEOMETRY")
        data = np.asarray(doc[0].data,dtype=float)
        selected = np.array([data[:,y,x] for x,y in points]).ravel()
        if not np.isfinite(selected).all():
            raise ValueError("NONFINITE_NATIVE_SAMPLE")
        return selected


def assess(np, fits, spec, image, weights):
    samples = pixels(np,fits,image,spec["points"])
    support = pixels(np,fits,weights,spec["points"])
    if np.any(support<=0):
        raise ValueError("INSUFFICIENT_NATIVE_SUPPORT")
    deviations = [float(np.max(np.abs(samples-h["values"]))) for h in spec["hypotheses"]]
    passing = [i for i,error in enumerate(deviations) if error<=spec["absoluteTolerance"]]
    if len(passing)!=1:
        raise ValueError("GEOMETRY_HYPOTHESIS_NOT_UNIQUE")
    index = passing[0]
    chosen = {key:spec["hypotheses"][index][key] for key in AXES}
    return dict(hypothesis=chosen,expectedConvention=chosen==spec["expectedAfterQualification"],
                residual=deviations[index],secondResidual=sorted(deviations)[1],
                imageSha256=sha(image),weightsSha256=sha(weights),supportSamples=len(support),
                reviewRequired=chosen!=spec["expectedAfterQualification"])


def self_test(np,fits,spec):
    def image_bytes(array):
        out = io.BytesIO()
        fits.PrimaryHDU(np.asarray(array,dtype=np.float32)).writeto(out)
        return out.getvalue()

    image = np.zeros((3,32,32))
    weights = np.ones_like(image)
    valid = image_bytes(weights)
    for h in spec["hypotheses"]:
        for i,(x,y) in enumerate(spec["points"]):
            image[:,y,x] = h["values"][3*i:3*i+3]
        outcome = assess(np,fits,spec,image_bytes(image),valid)
        assert outcome["hypothesis"]=={key:h[key] for key in AXES}
        assert outcome["residual"]==0 and outcome["supportSamples"]==24
    x,y = spec["points"][0]
    weights[1,y,x] = 0
    for im,wt,label in (
        (image_bytes(image),image_bytes(weights),"INSUFFICIENT_NATIVE_SUPPORT"),
        (image_bytes(np.zeros_like(image)),valid,"GEOMETRY_HYPOTHESIS_NOT_UNIQUE"),
        (image_bytes(np.zeros((2,32,32))),valid,"INVALID_FITS_GEOMETRY"),
    ):
        try:
            assess(np,fits,spec,im,wt)
        except ValueError as error:
            assert str(error)==label
        else:
            raise ValueError("Invalid fixture passed")
    return dict(referenceHypothesesIdentified=len(spec["hypotheses"]),negativeControls=3,nativeExecutions=0)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("runtime",type=Path)
    parser.add_argument("archive",type=Path)
    parser.add_argument("report",type=Path)
    parser.add_argument("--fits",nargs=2,type=Path,metavar=("RGB","WEIGHTS"))
    args=parser.parse_args()
    sys.path.insert(0,str(args.runtime))
    import numpy as np
    from astropy.io import fits

    spec=read_spec(args.archive)
    if args.fits:
        result=assess(np,fits,spec,*(path.read_bytes() for path in args.fits))
    else:
        result=self_test(np,fits,spec)
    result.update(schema="BKL046_CFA_GEOMETRY_EXPORT_ASSESSMENT_V1",
                  authenticationPerformed=False,admissionRequested=False)
    with args.report.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()
