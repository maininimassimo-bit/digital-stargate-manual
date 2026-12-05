"""Prepare an immutable aperture-only bank using the exact 2003 application replay."""
from hashlib import sha256
import json
import math
from pathlib import Path
import shutil
import sys

PLAN="b291cc0c719fbbc37389f6a760bb312d07ef1cf657e9bf95eaaa41e168476206"
REPLAY="4dcea93ab3d26c6d76e9142a76d7e6c55a8738fd6b29400b2be421388ebbb541"


def pin(raw):
    return sha256(raw).hexdigest()


def read(path, expected):
    raw=path.read_bytes()
    if pin(raw)!=expected:
        raise ValueError("Unexpected bytes: "+path.name)
    return raw


def wire(value):
    return (json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()


def put(path,raw):
    with path.open("xb") as out:
        out.write(raw)
    assert path.read_bytes()==raw


def main(root,base,deps):
    spec=json.loads(read(root/"protocollo.json",PLAN))
    source=base/"BKL046-IGAPS-fotometria-trasferita-2003-v1"
    known_raw=read(source/"fotometria.json",spec["stellarApplicationSha256"])
    outcomes=json.loads(read(source/"riscontro.json",spec["evaluated2003Sha256"]))
    selected={(row["field"],row["sourceId"]):row for row in outcomes}
    assert len(selected)==len(outcomes)==spec["cases"]
    known={(field,row["sourceId"]):row for field,rows in json.loads(known_raw).items() for row in rows}
    assert selected.keys()<=known.keys()
    replay=root/"replay-input"
    replay.mkdir()
    for path in source.iterdir():
        if path.is_file() and (path.suffix in {".adql",".csv",".vot"} or
                               path.name in {"protocollo.json","cataloghi.json"}):
            shutil.copyfile(path,replay/path.name)
    capture={}
    maximum=0.0

    def observe(field,star,ccd,x,y,a,b,ring,aperture,flux_a,flux_b):
        nonlocal maximum
        key=field,star
        if key not in selected:
            return
        assert key not in capture
        expected=known[key]
        assert (ccd,x,y)==(expected["ccd"],expected["x"],expected["y"])
        assert (flux_a,flux_b)==(expected["fluxA"],expected["fluxB"])
        arrays=[]
        for original,flux in ((a,flux_a),(b,flux_b)):
            core=list(map(float,original[aperture]))
            annulus=list(map(float,original[ring]))
            assert len(core)==49 and len(annulus)>100
            analytic=math.fsum(core)-len(core)*math.fsum(annulus)/len(annulus)
            error=abs(analytic-flux)
            assert error<=spec["tolerance"]["absolute"]+spec["tolerance"]["relative"]*abs(flux)
            maximum=max(maximum,error)
            arrays.append({"core":core,"annulus":annulus})
        capture[key]=(arrays,[flux_a,flux_b])

    script=read(source/"misura-2003.py",REPLAY).decode()
    marker='    load(program.encode(),"replay_2003")["main"](root,base,deps)'
    patch='''    line = '            counts["ACCEPTED"]+=1'
    assert program.count(line)==1
    instrumented=program.replace(line,
        '            observe(label,row["source_id"],ccd,x,y,p,q,ring,aperture,left,right)\\n'+line)
    replay_scope=load(instrumented.encode(),"replay_2003")
    replay_scope["observe"]=observe
    replay_scope["main"](root,base,deps)'''
    assert script.count(marker)==1
    scope={"__name__":"pinned_aperture_fixture","observe":observe}
    exec(compile(script.replace(marker,patch),"measure_with_aperture_observer.py","exec"),scope)
    scope["main"](replay,base,deps)
    assert (replay/"fotometria.json").read_bytes()==known_raw
    assert capture.keys()==selected.keys()
    actual=[]; descriptor=[]
    for idx,key in enumerate(selected,1):
        original,expected=capture[key]
        case=f"{key[0]}-{idx:04d}"
        frame=wire({"id":case,"A":original[0],"B":original[1]})
        assert len(frame)<=30000
        actual.append(frame)
        descriptor.append({"id":case,"bytes":len(frame),"sha256":pin(frame),"oracle":expected})
    assert len(descriptor)==562
    samples=b"".join(actual)
    put(root/"aperture-input.ndjson",samples)
    manifest={"schema":spec["schema"],"operation":spec["operation"],"protocolSha256":PLAN,
              "cases":descriptor,"caseCount":len(descriptor),"pixelsInCore":49,
              "pixelsInAnnulus":len(capture[next(iter(capture))][0][0]["annulus"]),
              "inputSha256":pin(samples)}
    put(root/"manifest.json",wire(manifest))
    result={"cases":len(descriptor),"inputSha256":pin(samples),"manifestSha256":pin(wire(manifest)),
            "maximumAnalyticVsArchivedAbsoluteDifference":maximum,"replayedStellarRowsByteIdentical":True,
            "scientificClosure":False,"pixInsightStarted":False}
    put(root/"verifica-input.json",wire(result))
    print(result,flush=True)


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
