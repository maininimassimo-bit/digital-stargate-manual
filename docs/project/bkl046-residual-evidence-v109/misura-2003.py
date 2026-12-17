"""Apply the existing masked stellar-aperture procedure to the frozen 2003 fields."""
from hashlib import sha256
import json
from pathlib import Path
import sys

PLAN = "3efcf428687c567cc364cd67913b8b8054fc525265f88b0b133cbb26f85f6a5f"


def pin(raw):
    return sha256(raw).hexdigest()


def read(path, expected):
    raw=path.read_bytes()
    if pin(raw)!=expected:
        raise ValueError("Unexpected file: "+path.name)
    return raw


def load(raw, name):
    scope={"__name__":"igaps_locked_helpers"}
    exec(compile(raw,name,"exec"),scope)
    return scope


def save(path, value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with path.open("xb") as stream:
        stream.write(raw)
    assert path.read_bytes()==raw
    return pin(raw)


def main(root, base, deps):
    p=json.loads(read(root/"protocollo.json",PLAN))
    survey=base/"BKL046-IGAPS-verifica-2003-v1"
    cohort=json.loads(read(survey/"coorte-finale-2003.json",p["cohortSha256"]))["fields"]
    tiles=json.loads(read(survey/"riscontro-input.json",p["fieldTileInputSha256"]))
    records={r["field"]:r for r in json.loads(read(root/"cataloghi.json",p["catalogSha256"]))}
    mask=load(read(base/"BKL046-IGAPS-sensibilita-Gaia-v1"/"misura.py",p["maskProgramSha256"]),"gaia_mask")
    sys.path.insert(0,str(deps))
    out={}
    chosen={}
    for field in cohort:
        name=field["family"]
        dates={r["utc"] for r in field["files"] if r["run"]==field["runs"][0]}
        date,=dates
        row=records[name]
        clean, audit=mask["angular_mask"](tiles["fieldMeasurements"][name],
            read(root/(name+".csv"),row["sha256"]),date,p["backgroundGaiaMaskArcsec"])
        read(root/(name+".vot"),row["votableSha256"])
        read(root/(name+".adql"),row["querySha256"])
        assert clean
        tiles["fieldMeasurements"][name]["tiles"]=clean
        chosen[name]=audit
        out[name]={(r["ccd"],*r["center"]) for r in clean}
    for row in tiles["validation"]:
        row["rows"]=[r for r in row["rows"] if (r["ccd"],*r["center"]) in out[row["field"]]]
    masked=save(root/"misure-mascherate.json",tiles)
    save(root/"maschera.json",chosen)
    program=read(base/"BKL046-IGAPS-applicazione-fotometria-v1"/"misura.py",
                 p["stellarApertureProgramSha256"]).decode()
    replacements={
        "23f84f77e335263efa2c6b0a29c10ecea3f6e88e7e8480f4645e2bd596d8db56":PLAN,
        'survey=base/"BKL046-IGAPS-verifica-prospettica-v1"':'survey=base/"BKL046-IGAPS-verifica-2003-v1"',
        'gaia=base/"BKL046-IGAPS-sensibilita-Gaia-v1"':'gaia=root',
        'coorte-2013.json':'coorte-finale-2003.json',
        'plan["maskedTilesSha256"]':f'"{masked}"',
        'root/"riscontro.json",detailed':'root/"fotometria.json",detailed',
        'root/"riepilogo.json",dict':'root/"fotometria-riepilogo.json",dict'
    }
    for old,new in replacements.items():
        assert program.count(old)==1
        program=program.replace(old,new)
    load(program.encode(),"replay_2003")["main"](root,base,deps)


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
