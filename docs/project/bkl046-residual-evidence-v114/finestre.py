from hashlib import sha256
import json
from pathlib import Path
import sys

PLAN = "07d40915002977eda7463d1cdf90c4f36755338d4e6de15ac8e8649abfff9de1"


def read(path, expected):
    raw=path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Unexpected SHA256 for {path}")
    return raw


def load(raw,file):
    scope={"__name__":"locked_module"}
    exec(compile(raw,str(file),"exec"),scope)
    return scope


def measure(cohort, acquisition, survey, pair):
    empty=[pair["np"].array([],dtype=float)]*5
    fields={}
    for f in cohort["fields"]:
        a,b=f["runs"]
        files=[[row for row in acquisition["frames"] if row["run"]==run] for run in (a,b)]
        assert all([row["ccd"] for row in group]==[1,2,3,4] for group in files)
        other=[pair["load"](survey/"frames",row,acquisition["confidence"]) for row in files[1]]
        found=[]
        counters={}
        for row in files[0]:
            frame=pair["load"](survey/"frames",row,acquisition["confidence"])
            counts,tiles=pair["paired_tiles"](frame,other,empty)
            counters[row["ccd"]]=dict(counts)
            for tile in tiles:
                sky=frame["wcs"].pixel_to_world(*tile["center"]).icrs
                tile["sky"]=[float(sky.ra.deg),float(sky.dec.deg)]
                found.append(tile)
        name=f["family"]
        fields[name]={"tiles":found,"selection":counters,"runs":[a,b]}
        print(name,len(found),flush=True)
    return {"fieldMeasurements":fields}


def main(root,survey,deps,base):
    plan=json.loads(read(root/"protocollo-misura.json",PLAN))
    cohort=json.loads(read(survey/"coorte.json",plan["cohortSha256"]))
    acquisition=json.loads(read(survey/"acquisizione.json",plan["acquisitionSha256"]))
    verify=json.loads(read(survey/"verifica-header.json",plan["headerSha256"]))
    assert verify["framesVerified"]==176 and verify["mapsVerified"]==8
    assert acquisition["cohortSha256"]==plan["cohortSha256"]
    helpers=base/"BKL046-IC1805-IGAPS-rumore-pose-appaiate-v1"/"misura.py"
    sys.argv.insert(1,str(deps))
    pair=load(read(helpers,plan["pairMeasureSha256"]),helpers)
    pair["MAP"]=survey
    fields=[night[role] for night in cohort["nights"] for role in ("nominalFirst","offsetFirst")]
    assert len(fields)==22
    tiles=measure({"fields":fields},acquisition,survey,pair)
    pair["seal"](root/"finestre.json",tiles)
    print("WINDOWS_SHA",sha256((root/"finestre.json").read_bytes()).hexdigest(),flush=True)


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
