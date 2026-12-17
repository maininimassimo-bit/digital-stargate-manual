"""Join real disk mock receipts to the offline classifier, without native claims."""
from hashlib import sha256
import json
from pathlib import Path
import sys

READER="BKL046-Drizzle-centering-reader-v1"
BINDER="BKL046-Drizzle-centering-binding-v1"
CLASSIFIER="BKL046-Drizzle-centering-classifier-v1"


def digest(data):
    return sha256(data).hexdigest()


def compact(value):
    return json.dumps(value,sort_keys=True,separators=(",",":")).encode()


def require(value,label):
    if not value:
        raise ValueError(label)


def read(path,pin):
    data=path.read_bytes()
    require(digest(data)==pin, "version mismatch: "+path.name)
    return data


def classify(dir, scenario, binding, manifest, classifier, config, fixture_directory):
    terminal=json.loads((dir/"terminal.json").read_bytes())
    context=terminal["context"]
    require(context["reservation"]=="synthetic-"+scenario and
            context["bindingSha256"]==config["pins"][BINDER+"/inputs/binding.json"],
            "mock context ID")
    layout=json.loads((dir/"layout.json").read_bytes())
    require(layout["context"]==context and digest(bytes.fromhex(layout["bytes"]))==layout["sha256"] and
            layout["bytes"]=="0000803f000000800000003e","same-process layout receipt")
    linked=0
    prepared=[]
    maps={r["id"]:r for r in manifest["arms"]}
    for row in binding["arms"]:
        name=row["armId"]
        intent_path=dir/(name+".intent.json")
        output_path=dir/(name+".outputs.json")
        if not output_path.is_file():
            continue
        intent=json.loads(intent_path.read_bytes())
        out=json.loads(output_path.read_bytes())
        cleanup=json.loads((dir/(name+".cleanup.json")).read_bytes())
        require(all(item["context"]==context and item["id"]==name for item in (intent,out,cleanup))
                and intent["packetSha256"]==row["boundPacketSha256"] and
                cleanup["state"]=="CAPTURED_VIEWS_CLOSED","receipt context")
        arm=maps[name]
        require(row["typedInputSha256"]==arm["sourceSha256"] and
                row["archivedSidecarTemplateSha256"]==arm["sidecarTemplateSha256"],"template origin")
        planes={}
        for role,meta in out["snapshots"].items():
            require(role in ("integration","weight") and
                    meta["file"]==name+"."+role+".f32le","plane name from worker")
            claim=json.loads((dir/(meta["file"]+".layout-link.json")).read_bytes())
            require(claim==dict(context=context, view=meta["view"], leaf=meta["file"],
                                planeSha256=meta["sha256"],layoutSha256=layout["sha256"]),
                    "layout-to-plane association")
            raw=read(dir/meta["file"],meta["sha256"])
            require(len(raw)==meta["bytes"]==16384,"plane bytes")
            planes[role]={key:meta[key] for key in ("file","sha256","bytes")}
            linked+=1
        require(set(planes)=={"integration","weight"},"both planes")
        prepared.append(dict(id=name, inputs=dict(
            sourceSha256=arm["sourceSha256"],offlineSidecarTemplateSha256=arm["sidecarTemplateSha256"],
            requestedPacketSha256=digest(compact(arm["requestedParameters"]))),
            geometry=[64,64,1],encoding="Float32LE",process="DrizzleIntegration",
            capture=dict(origin="fixture-simulator",pidScoped=False,reservationBound=False,
                         runtimePin=config["runtimePin"]),planes=planes))
    if scenario=="bad-plane":
        require(terminal["state"]=="STOPPED_RETAINED_NO_RETRY" and terminal["attempted"]==2
                and terminal["completed"]==1 and terminal["viewsRemaining"]==2
                and linked==2,"partial result retained")
        return dict(classification="INCOMPLETE_NOT_CLASSIFIED", verifiedPlaneLinks=linked,
                    completedArms=1)
    require(len(prepared)==terminal["completed"]==terminal["attempted"]==8 and linked==16
            and terminal["state"]=="OUTPUTS_RETAINED_FOR_POSTEXIT_AUDIT", "complete mock terminal")
    spec=dict(runtimePin=config["runtimePin"],fixtureManifestSha256=config["pins"][READER+"/fixture.json"])
    evidence=dict(schema="BKL046_SIMULATED_CENTERED_READER_CAPTURE_V1",origin="fixture-simulator",
                  fixtureManifestSha256=spec["fixtureManifestSha256"],arms=prepared)
    classification=classifier["examine"](dir,evidence,manifest,
                      classifier["check_fixture"](manifest,fixture_directory),spec)
    expected=scenario.upper()+"_THROUGH_OBSERVABLE"
    require(classification["classification"]==expected,"wrong simulated classification")
    return dict(classification=expected,verifiedPlaneLinks=linked,completedArms=8)


def main():
    base,folder=map(Path,sys.argv[1:])
    raw=Path(__file__).with_name("protocollo.json").read_bytes()
    config=json.loads(raw)
    lookup=config["pins"]
    manifest_path=base/READER/"fixture.json"
    manifest=json.loads(read(manifest_path,lookup[READER+"/fixture.json"]))
    p=BINDER+"/inputs/binding.json"
    binding=json.loads(read(base/p,lookup[p]))
    p=CLASSIFIER+"/misura.py"
    classifier={"__name__":"pinned_offline_classifier"}
    exec(compile(read(base/p,lookup[p]),str(base/p),"exec"),classifier)
    scenarios={name:classify(folder/name,name,binding,manifest,classifier,config,manifest_path.parent)
               for name in ("retained","collapsed","bad-plane")}
    replay=json.loads((folder/"sequenza.json").read_bytes())
    require({name:item["completed"] for name,item in replay.items()}==
            {name:item["completedArms"] for name,item in scenarios.items()},"count reconciliation")
    files={p.relative_to(folder).as_posix():digest(p.read_bytes())
           for p in sorted(folder.rglob("*")) if p.is_file()}
    result=dict(schema="BKL046_CENTERED_DRIZZLE_REAL_DISK_MOCK_V1",
                protocolSha256=digest(raw),scenarioResults=scenarios,physicalFiles=len(files),
                fileSetSha256=digest(compact(files)),nativeExecutions=0,scientificClosures=0,
                activeReservationVerified=False,admissionRequested=False)
    with (folder/"riepilogo.json").open("x",encoding="utf-8",newline="\n") as file:
        file.write(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print(json.dumps(result,sort_keys=True))


if __name__=="__main__":
    main()
