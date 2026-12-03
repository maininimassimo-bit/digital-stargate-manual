from hashlib import sha256
from pathlib import Path
import json
import sys


EXPECTED_FITS = "bc354fee58fc6a7841f01ef3cba34c4452d41678d3262acdf47e856e923548d1"
EXPECTED_BASELINE = "c47fc8bf208c5f1b98885e98272ddbf8bb1384133378bb12f9e8f3b2eedcc430"
WIDTH, HEIGHT = 2046, 4094
SOURCES = ((511,1024,4,500.),(1400,3070,192,300.))


def checked(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Frozen input differs: {path.name}")
    return data


def main():
    directory, packages, archive = map(Path,sys.argv[1:])
    sys.path.insert(0,str(packages))
    from astropy.io import fits
    import numpy as np
    from io import BytesIO

    reference = json.loads(checked(archive/"BKL046-MARS-DECam-controllo-campioni-negativi-20261203"/"riscontro.json",
                                   EXPECTED_BASELINE))
    field = reference["fields"]["Orion"]
    if field["inputSha256"] != EXPECTED_FITS or field["negativePixels"] != 3971731:
        raise ValueError("Unexpected baseline field identity")
    contents = checked(archive/"BKL046-MARS-DECam-ingressi-piano-20261203"/"Orion-DECam-r-pilot-epoca.fits",EXPECTED_FITS)
    with fits.open(BytesIO(contents),memmap=False) as stack:
        if len(stack)!=1 or stack[0].verify_checksum()!=1 or stack[0].verify_datasum()!=1:
            raise ValueError("Invalid input FITS checksums")
        original=stack[0].data.astype(np.float64)
    if original.shape!=(HEIGHT,WIDTH) or not np.isfinite(original).all():
        raise ValueError("Unexpected input samples")

    x=np.arange(WIDTH)[None,:]/(WIDTH-1)-.5
    y=np.arange(HEIGHT)[:,None]/(HEIGHT-1)-.5
    # Analytic injection in detector coordinates, with arbitrary zero level.
    gradient=1300*x-850*y+300*(x*x+y*y)
    fixtures=[]
    clean=original.copy()
    leakage=np.zeros_like(clean)
    for (cx,cy,sigma,amplitude),fraction in zip(SOURCES,(.22,.35),strict=True):
        radius=3*sigma
        if not (radius<=cx<WIDTH-radius and radius<=cy<HEIGHT-radius):
            raise ValueError("Synthetic source extends beyond the detector")
        bounds=(slice(cy-radius,cy+radius+1),slice(cx-radius,cx+radius+1))
        xx,yy=np.meshgrid(np.arange(-radius,radius+1)/sigma,np.arange(-radius,radius+1)/sigma)
        profile=np.exp(-(xx*xx+yy*yy)/2)
        basis=np.stack([np.ones_like(profile),xx,yy,profile],axis=-1).reshape(-1,4)
        clean[bounds]+=amplitude*profile
        leakage[bounds]+=fraction*amplitude*profile
        fixtures.append((bounds,basis,amplitude))
    injected=clean+gradient
    center=gradient-np.median(gradient)
    rms_truth=float(np.sqrt(np.mean(center**2)))

    def evaluate(model):
        if model.shape!=original.shape or not np.isfinite(model).all():
            raise ValueError("Invalid proposed model samples")
        diff=model-gradient
        offset=float(np.median(diff))
        centered=diff-offset
        gmodel=model-float(np.median(model))
        gain=float(np.mean(gmodel*center)/np.mean(center**2))
        corrected=injected-model+offset
        amplitude=[]
        for bounds,basis,expected in fixtures:
            signal=(corrected[bounds]-original[bounds]).ravel()
            recovered=float(np.linalg.lstsq(basis,signal,rcond=None)[0][-1])
            amplitude.append(dict(expected=expected,recovered=recovered,ratio=recovered/expected))
        return dict(offsetFromTruth=offset,gradientProjectionGain=gain,
                    gradientErrorRmsRelative=float(np.sqrt(np.mean(centered**2))/rms_truth),
                    correctedMedianAbsoluteError=float(np.median(np.abs(corrected-clean))),
                    correctedMaxAbsoluteError=float(np.max(np.abs(corrected-clean))),
                    probes=amplitude)

    # Include two models with good large-scale background agreement and different source behavior.
    modes = [
        ("reference",lambda:gradient.copy()),
        ("referenceWithOffset",lambda:gradient+180.),
        ("zeroModel",lambda:np.zeros_like(gradient)),
        ("reversedModel",lambda:-gradient),
        ("sourceLeakage",lambda:gradient+leakage),
    ]
    outputs={name:evaluate(get_model()) for name,get_model in modes}
    np.testing.assert_allclose([outputs["reference"]["gradientErrorRmsRelative"],
                                outputs["referenceWithOffset"]["gradientErrorRmsRelative"]],[0.,0.],atol=1e-12)
    np.testing.assert_allclose([outputs["zeroModel"]["gradientErrorRmsRelative"],
                                outputs["reversedModel"]["gradientErrorRmsRelative"]],[1.,2.],atol=1e-12)
    np.testing.assert_allclose([p["ratio"] for p in outputs["sourceLeakage"]["probes"]],[.78,.65],atol=5e-12)
    np.testing.assert_allclose([p["ratio"] for p in outputs["reference"]["probes"]],[1.,1.],atol=5e-12)
    np.testing.assert_allclose(outputs["referenceWithOffset"]["offsetFromTruth"],180.,atol=1e-10)
    result=dict(schema="BKL046_DECAM_MGC_INJECTED_MODEL_VALIDATION_V1",fitsSha256=EXPECTED_FITS,
                prereadbackBaselineSha256=EXPECTED_BASELINE,gradient=dict(xCoefficient=1300,yCoefficient=-850,bowlCoefficient=300),
                probes=[dict(x=cx,y=cy,sigmaPixels=sigma,amplitude=v) for cx,cy,sigma,v in SOURCES],
                outcomes=outputs,nativeModelChecked=False,scientificClosures=0)
    with (directory/"riscontro.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()


