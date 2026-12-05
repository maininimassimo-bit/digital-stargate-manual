"""Build a coverage-only artifact from a previously sealed aperture bank."""
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import sys

POLICY="e4936cec36a91d45df75b62f8dc02c09a15dd3e936107221b61b686175c1ab11"
ROLES=("nominalFirst","offsetFirst")


def pin(raw):
    return sha256(raw).hexdigest()


def load(path,expected):
    raw=path.read_bytes()
    if pin(raw)!=expected:
        raise ValueError(f"Input hash differs: {path.name}")
    return json.loads(raw)


def counts(rows):
    values=[[0]*4 for _ in range(4)]
    seen=set()
    for row in rows:
        name=row["sourceId"]
        assert name not in seen
        seen.add(name)
        a,b=row["ccd"],row["partnerCCD"]
        assert type(a) is type(b) is int and 1<=a<=4 and 1<=b<=4
        left,right=row["fluxA"],row["fluxB"]
        assert isfinite(left) and isfinite(right)
        if left>0 and right>0:
            values[a-1][b-1]+=1
    return values


def tally(cohort, apertures):
    report=[]
    seen_fields=set()
    for match in cohort["nights"]:
        a,b=(match[role] for role in ROLES)
        assert a["night"]==b["night"]
        result=dict(night=a["night"],priority=[match["seconds"],match["skySeparationDegrees"],
                    match["gapDifferenceSeconds"],a["runs"],b["runs"]])
        for role,pair in zip(ROLES,(a,b),strict=True):
            name=pair["family"]
            assert name not in seen_fields
            seen_fields.add(name)
            result[role]=dict(field=name,runs=pair["runs"],counts=counts(apertures[name]))
        report.append(result)
    assert set(apertures)==seen_fields
    return report


def save(target,report):
    raw=(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with target.open("xb") as output:
        output.write(raw)
    assert target.read_bytes()==raw
    print(pin(raw))


def main(root,source,cohort_path):
    protocol=load(root/"protocollo.json",POLICY)
    cohort=load(cohort_path,protocol["sealedDemoCohortSha256"])
    raw=load(source/"misure.json",protocol["retrospectiveInputs"]["misure.json"])
    report=dict(schema="BKL046_IGAPS_APERTURE_COUNTS_ONLY_V1",
                mode="RETROSPECTIVE_REGRESSION",selectionInputs=tally(cohort,raw))
    save(root/"conteggi.json",report)


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
