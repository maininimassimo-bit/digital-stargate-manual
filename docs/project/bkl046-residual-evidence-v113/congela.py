"""Create a byte-pinned acquisition manifest from the matched-night inventory."""
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0,sys.argv.pop(1))
from astropy.io import fits

PLAN="cc8b975685a1601ecec24daac274ef73e5c6033d16339833cf3f0d3c4276768e"
INDEX="dd3dbb16d8950b2d9ef445870e05e5d2823c27e456b489a3c04aeb050a514342"


def read(path,pin):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==pin
    return raw


def main(root,index,out):
    plan=json.loads(read(root/"protocollo.json",PLAN))
    inventory=json.loads(read(root/"inventario.json",plan["inventorySha256"]))
    read(index,INDEX)
    blocked=set(plan["excludePreviouslyAnalyzedOrReservedFields"])
    eligible=[]
    excluded=[]
    for row in inventory["bestOtherFieldMatchesPerNight"]:
        a,b=row["nominalFirst"],row["offsetFirst"]
        names={a["family"],b["family"]}
        assert len(names)==2 and a["night"]==b["night"]
        if names&blocked:
            excluded.append(dict(night=a["night"],blockedFamilies=sorted(names&blocked),runs=a["runs"]+b["runs"]))
        else:
            eligible.append(row)
    run_ids={run for row in eligible for role in ("nominalFirst","offsetFirst") for run in row[role]["runs"]}
    fields={row[role]["family"] for row in eligible for role in ("nominalFirst","offsetFirst")}
    assert len(run_ids)==4*len(eligible) and len(fields)==2*len(eligible)
    records={}
    with fits.open(index,memmap=False) as hdus:
        for row in hdus[1].data:
            run=int(row["run"])
            if run not in run_ids:
                continue
            ccd=int(row["ccd"])
            key=(run,ccd)
            assert key not in records
            records[key]=dict(run=run,ccd=ccd,field=row["fieldid"].strip(),utc=row["utstart"].strip(),
                grade=row["qcgrade"].strip(),exposureSeconds=float(row["exptime"]),
                seeingArcsec=float(row["seeing"]),url=row["url"].strip(),confmap=row["confmap"].strip())
    assert len(records)==4*len(run_ids)
    for match in eligible:
        for role in ("nominalFirst","offsetFirst"):
            pair=match[role]
            a,b=pair["runs"]
            pair["files"]=[records[(run,ccd)] for run in (a,b) for ccd in (1,2,3,4)]
            assert all(item["field"].startswith(pair["family"]) and item["utc"].startswith(pair["night"])
                       for item in pair["files"])
    cohort=dict(schema="BKL046_IGAPS_FROZEN_TEMPORAL_COHORT_V1",protocolSha256=PLAN,
                inventorySha256=plan["inventorySha256"],nights=eligible,explicitExclusions=excluded,
                fields=len(fields),runs=len(run_ids),frames=len(records),pixelArraysRead=0,
                selectedFromMetadataOnly=True,scientificClosure=False)
    raw=(json.dumps(cohort,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with out.open("xb") as stream:
        stream.write(raw)
    print(sha256(raw).hexdigest(),len(eligible),len(records),excluded)


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
