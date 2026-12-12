"""Verify the N6 raw-to-InstCal mapping and saturation for recovered SMP31 frames."""
from hashlib import sha256
import json
from pathlib import Path
import sys


ROOT=Path(__file__).parent.parent
RAW=ROOT/"BKL046-DeMCELS-SMP31-segnale-raw-N6-20261206"
RECOVERED=ROOT/"BKL046-DeMCELS-SMP31-file-esclusi-20261206"
MEASURE=ROOT/"BKL046-DeMCELS-SMP31-segnale-raw-20261206/misura.py"
PINS={
    "rawManifest":"a06895fcf75341cea5535b5d9fca98db9ad5b22ce25758e6ccb3523f41d6ccd9",
    "measure":"612aadb32fc2063af81034f127f64c134afa846c73c33b03f2ca0d457f8858b0",
    "recovered":"8a23314c35e2e460c89a756b299e559209825d92a2536d677148546a5c785d21",
}


def pinned(path,key):
    val=path.read_bytes()
    if sha256(val).hexdigest()!=PINS[key]:
        raise ValueError(f"{path.name}: fingerprint differs")
    return val


def run():
    code=pinned(MEASURE,"measure").decode("utf-8")
    roots={"__name__":"pinned_code","__file__":str(MEASURE)}
    for old,new in (('header.get("CCDNUM") == 25','header.get("CCDNUM") == 37'),
                    ('"S1"','"N6"'),('(25,25,"N6","N6")','(37,37,"N6","N6")'),
                    ('raw S1','raw N6'),('"rawS1Hdu"','"rawN6Hdu"')):
        code=code.replace(old,new)
    exec(compile(code,str(MEASURE),"exec"),roots)
    raw=json.loads(pinned(RAW/"raw-detectors.json","rawManifest"))["exposures"]
    reduced=json.loads(pinned(RECOVERED/"riscontro.json","recovered"))["observations"]
    inputs={r["exposure"]:r for r in raw}
    records=[]
    for r in reduced:
        exp=r["measurements"]["exposureNumber"]
        row=dict(scienceDetector=r["scienceSubset"],fullMask=r["fullMask"],
                 detectorsContainingSource=[dict(actualFitsHduIndex=r["actualHduIndex"])])
        calc=roots["inspect"](RAW,RECOVERED,inputs[exp],row)
        assert calc["exposureSeconds"]==r["exposureSeconds"] and set(calc["rawAmplifiers"])=={"A"}
        records.append(dict(version=r["version"],observation=r["observation"],**calc))
    assert len(records)==4
    return dict(schema="BKL046_SMP31_N6_RAW_SIGNAL_AND_DQ_REPLAY_V1",pins=PINS,
                comparesSameRawExposureAcrossProcessingVersions=True,
                rawTriggerMeasuredWithVendorHeaderThreshold=True,
                absoluteLinearityQualified=False,scientificClosure=False,observations=records)


if __name__=="__main__":
    data=run()
    with Path(sys.argv[1]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(data,out,indent=2,allow_nan=False)
        out.write("\n")

