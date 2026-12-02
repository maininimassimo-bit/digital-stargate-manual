"""Check repeatability of each STIS grating in detector count space."""
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path
import sys

PIN = "2fcfd6afa6d40d34b38e9f6ab6b36dfd5537dfa8746cc338512740be08b93b71"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, required=True)
    arg = parser.parse_args()
    sys.path.insert(0, str(arg.site.resolve()))
    import numpy as np
    from astropy.io import fits

    root = Path(__file__).resolve().parent
    receipt = (root/"acquisizione.json").read_bytes()
    if sha256(receipt).hexdigest() != PIN:
        raise ValueError("Acquisition receipt changed")
    samples, exposures = {}, []
    for record in json.loads(receipt)["products"]:
        if record["product"] != "flt":
            continue
        raw = (root/record["file"]).read_bytes()
        if sha256(raw).hexdigest() != record["sha256"]:
            raise ValueError("FLT digest differs")
        with fits.open(io.BytesIO(raw),memmap=False) as image:
            sci = np.asarray(image["SCI",1].data,dtype=float)
            dq = np.asarray(image["DQ",1].data,dtype=np.uint16)
            exptime = float(image["SCI",1].header["EXPTIME"])
            if sci.shape != (128,1024) or sci.shape != dq.shape or exptime <= 0:
                raise ValueError("Unexpected detector array")
        center = int(np.argmax(np.median(sci[:,32:-32],axis=1)))
        if not 25 <= center < len(sci)-25:
            raise ValueError("Trace outside usable rows")
        trace, quality = sci[center-5:center+6], dq[center-5:center+6]
        sides = np.r_[sci[center-24:center-14],sci[center+15:center+25]]
        background = np.median(sides,axis=0)
        valid = np.all(quality==0,axis=0)
        rate = np.sum(trace-background,axis=0)/exptime
        exposures.append({"file":record["file"],"optElem":record["grating"],"traceRowZeroBased":center,
                          "exposureSeconds":exptime,"traceSaturationFlagged":int(np.count_nonzero(quality&256)),
                          "validTraceColumns":int(np.count_nonzero(valid))})
        samples.setdefault(record["grating"],[]).append((rate,valid))
    pairs = {}
    for grating, pair in samples.items():
        (first, m1),(second, m2) = pair
        columns = np.arange(len(first))
        keep = m1&m2&(first>0)&(second>0)&(columns>=32)&(columns<992)
        common = int(np.count_nonzero(keep))
        if common < 500:
            pairs[grating] = {"sharedValidColumns":common,"status":"INSUFFICIENT_VALID_COLUMNS"}
            continue
        ratio = second[keep]/first[keep]-1
        if not np.isfinite(ratio).all():
            raise ValueError("Nonfinite repeat ratio")
        pairs[grating] = {"sharedValidColumns":int(np.count_nonzero(keep)),
                          "medianSecondOverFirstMinusOne":float(np.median(ratio)),
                          "p95AbsoluteFractionalDifference":float(np.quantile(np.abs(ratio),0.95))}
    report = {"schema":"BKL046-NGSL-STIS-repeat-counts-v1","acquisitionSha256":PIN,
              "minimumSharedValidColumns":500,"halfAperturePixels":5,"backgroundOffsetsPixels":[[-24,-15],[15,24]],
              "columnRangeZeroBasedHalfOpen":[32,992],"exposures":exposures,"pairs":pairs,
              "wavelengthOrFluxCalibrated":False,"scientificClosures":0}
    out = (json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    file = root/"riscontro-ripetibilita.json"
    if not file.exists():
        with file.open("xb") as stream:
            stream.write(out)
    if file.read_bytes()!=out:
        raise ValueError("Nonreproducible result")
    print(json.dumps({"sha256":sha256(out).hexdigest(),"exposures":exposures,"pairs":pairs}))


if __name__ == "__main__":
    main()
