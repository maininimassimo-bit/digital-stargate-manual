"""Count DR4 counterpart and standardised photometry coverage on the frozen M42 cohort."""
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys

INPUTS={
    "dr4-crossmatch.csv":"8a4170570cb1327f74412d51dc7feddf0ef48572bfc00fd8c5580ade4e42c25d",
    "dr4-gspc.csv":"34c11d1ca70e2dd9423ab3f183edb0eb246ea9e9e10f59fdafbe878392c01c80",
    "dr4-xp-availability.csv":"c5a420b01838a6249f10f71cbac1765ba17bbcddc2d8c7384f06e15ad7d4ee08",
}
COHORT="00a1890bcb331af2510af5f1afff78e291ed6b77d7762c9400c09b2b80d6a676"


def read(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Pin differs for {path.name}")
    return raw.decode("utf-8-sig")


def main():
    directory,cohort_path,output=map(Path,sys.argv[1:])
    c=json.loads(read(cohort_path,COHORT))
    ids=set(c["sourceIds"])
    cross,gspc,flags=[list(csv.DictReader(StringIO(read(directory/file,pin)))) for file,pin in INPUTS.items()]
    probable=[item for item in cross if item["probable_match"]=="true"]
    left={item["dr3_source_id"] for item in probable}
    right={item["source_id"] for item in probable}
    if left!=ids or len(right)!=len(left) or len(left)!=len(probable) or len(left)!=44:
        raise ValueError("Nonunique DR3–DR4 counterpart")
    if any(float(item["angular_distance"])>=60 or not -.25<=float(item["magnitude_difference"])<=.35 for item in probable):
        raise ValueError("Unexpected Gaia probable-match domain")
    if len(flags)!=44 or {item["source_id"] for item in flags}!=right or not {item["source_id"] for item in gspc}<=right:
        raise ValueError("Unexpected coverage")
    result={"cohortSha256":COHORT,"inputPins":INPUTS,"uniqueProbableMatches":len(right),
            "candidatePairs":len(cross),"changedSourceIds":sum(item["source_id"]!=item["dr3_source_id"] for item in probable),
            "reportedMeanXpSpectraAvailable":sum(item["has_xp"]=="true" for item in flags),
            "brighterThanPublishedJkcRange":sum(float(item["phot_g_mean_mag"])<10 for item in flags),
            "brighterThanPublishedSdssRange":sum(float(item["phot_g_mean_mag"])<13.6 for item in flags),
            "publishedGspcRows":len(gspc),"publishedV":sum(bool(item["v_jkc_mag"]) for item in gspc),
            "publishedBAndV":sum(bool(item["b_jkc_mag"] and item["v_jkc_mag"]) for item in gspc),
            "reportedGreenCalibrationQualified":False,"scientificClosures":0}
    with output.open("x",encoding="utf-8",newline="\n") as f:
        print(json.dumps(result,indent=2,sort_keys=True,allow_nan=False),file=f)


if __name__=="__main__":
    main()