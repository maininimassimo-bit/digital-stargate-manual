"""Stage the pinned Orion witness and science inputs without requesting admission."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import runpy
import stat
import sys
import tempfile
import xml.etree.ElementTree as ET
from zipfile import ZipFile

ROOT=Path(__file__).parent.parent
N11B=ROOT/"BKL046-N11B-Drizzle-cattura-testimoni-20261204/collauda.py"
DQ=ROOT/"BKL046-N11B-Drizzle-DQ-geometria-20261204/valuta.py"
GEOMETRY=ROOT/"BKL046-N11B-Drizzle-testimone-frazionario-20261204/testimone.py"
ARCHIVE=ROOT/"BKL046-Orion-F658N-XDRZ-traslazione-20261204/Orione-F658N-XDRZ.zip"
GATE=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1")
GATE_PIN="61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150"
PIX_PIN="76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943"
OPERATION="BKL046_ORION_F658N_DRIZZLE_PHASE_PAIR_001"
OUTPUT=Path("O:/")
EVIDENCE={
    "projection":("BKL046-Orion-F658N-legame-testimone-R4-20261204/collega.py",
                  "3007331a6c14d7e11205c79fa1d2ca06c16771e24a294add7d45c13cf15612a4"),
    "numeric":("BKL046-Orion-F658N-valutatore-cattura-20261204/valuta.py",
               "3311204406f05a92449a2dbb204ab1bddb51f7830794fbe825517b69fd04c11c"),
    "terminal":("BKL046-Orion-F658N-cattura-e-uscita-R4-20261204/verifica.py",
                "508f3c5196708e6ada1d58b10b6209aa6d3839418bd3e0f66bd800c7727054c6"),
}


def need(ok,message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def read(path,pin):
    raw=path.read_bytes()
    need(digest(raw)==pin,"FILE_PIN:"+path.name)
    return raw


def module(path,pin):
    read(path,pin)
    return runpy.run_path(str(path))


def load():
    mount=module(N11B,"bfb7e0590ae1afbda14324e4778f593d7763fa4e84c7b47dfc882db43b435b55")
    dq=module(DQ,"d24e2a178bae96b6b99f1f2104a79123f22be7da1553048fa13f65df6adbf294")
    geo=module(GEOMETRY,"1ae130e4dd3df83c28f2fd81d7eda3db808594fe0fcea4cb3fa1ad0144539e47")
    for path,pin in EVIDENCE.values():
        read(ROOT/path,pin)
    read(GATE/"MANIFEST-R4.json",GATE_PIN)
    raw=read(ARCHIVE,"cc8e8f5e3bdec4552ec7d4b29db5e3d49cce83787f319b1c9504932971c7351e")
    with ZipFile(BytesIO(raw)) as z:
        manifest=dq["decode"](z.read("manifest.json"))
        need(set(z.namelist())==set(manifest)|{"manifest.json"} and len(z.namelist())==12,"SCIENCE_ROSTER")
        science={name:z.read(name) for name in manifest}
        need(all({"bytes":len(raw),"sha256":digest(raw)}==manifest[n] for n,raw in science.items()),
             "SCIENCE_MEMBER_PIN")
        source_plan=science.pop("piano-riferimento.json")
    g,d=mount["read_families"](dq)
    ET.register_namespace("","http://www.pixinsight.com/xdrz")
    ET.register_namespace("xsi","http://www.w3.org/2001/XMLSchema-instance")
    return mount,dq,geo,{"geometry":g,"dq":d,"science":science},digest(raw),digest(source_plan)


def check_root(target):
    need(target.drive=="O:" and target==target.resolve(strict=True) and target.is_dir()
         and target!=OUTPUT,"STAGE_ROOT")
    for part in (target,*target.parents):
        st=part.lstat()
        need(stat.S_ISDIR(st.st_mode) and not st.st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT,
             "STAGE_ROOT_REPARSE")


def plans(libraries, staged):
    _mount,dq,geo,sets,archive,plan=libraries
    witness=[]
    for scale in (1,2):
        x,y=geo["probes"](scale)
        g="geometry"
        witness.append(dict(family=g,scale=scale,pixfrac=.7,variant="unmasked",rejection=False,
                            x=x,y=y,inputs=[f"{g}/reference.xdrz",f"{g}/shifted.xdrz"]))
    for scale in (1,2):
        x,y=dq["dq_probes"](scale)
        for kind in dq["KINDS"]:
            witness.append(dict(family="dq",scale=scale,pixfrac=.7,variant=kind,rejection=kind!="unmasked",
                                x=x,y=y,inputs=["dq/reference.xdrz",f"dq/shifted-{kind}.xdrz"]))
    science=[]
    for phase in (0.,.5):
        for mode in ("fixed","registered"):
            for label in ("quiet","dq-probe"):
                path=f"science/phase-{int(phase*10)}-{mode}-{label}.xdrz"
                science.append(dict(family="science",scale=1,pixfrac=.7,phase=phase,mode=mode,label=label,
                                    rejection=True,inputs=[path],source=f"science/{label}.xisf"))
    need(all(p in staged for row in witness+science for p in row["inputs"]),"STAGE_PLAN_REF_UNBOUND")
    return {"schema":"BKL046_ORION_F658N_ORDERED_STAGE_PLAN_V1","operation":OPERATION,
            "pixInsightBuild":1719,"pixInsightSha256":PIX_PIN,"r4ManifestSha256":GATE_PIN,
            "geometryArchiveSha256":dq["GEOMETRY_ARCHIVE"],"dqArchiveSha256":dq["DQ_ARCHIVE"],
            "scienceArchiveSha256":archive,"sciencePlanSha256":plan,
            "witnessOperations":witness,"scienceOperations":science,
            "requiresWitnessProjectionBeforeScience":True,"bindings":EVIDENCE}


def mount_candidate(target,libraries):
    check_root(target)
    need(not any(target.iterdir()),"STAGE_NOT_EMPTY")
    mount,dq,_geo,sets,_archive,_plan=libraries
    staged={}
    for family,files in sets.items():
        local=target/family
        original, absolute,_=mount["stage_family"](local,files,digest,ET)
        for path,sha in absolute.items():
            name=Path(path).name
            relative=f"{family}/{name}"
            staged[relative]={"originalSha256":original[name],"stagedSha256":sha}
    plan=dq["encode"](plans(libraries,staged))
    catalog=dq["encode"]({"schema":"BKL046_ORION_F658N_STAGE_MANIFEST_V1",
                          "stageRoot":target.as_posix(),"planSha256":digest(plan),"assets":staged,
                          "stageOnly":True,"containsTicket":False,"containsLauncher":False})
    mount["write_once"](target/"plan.json",plan)
    mount["write_once"](target/"manifest.json",catalog)
    verify_candidate(target,libraries,digest(catalog))
    return digest(catalog)


def verify_candidate(target,libraries,pin):
    check_root(target)
    _,dq,_,sets,_,_=libraries
    catalog=dq["decode"](read(target/"manifest.json",pin))
    assets=catalog["assets"]
    need(catalog["stageOnly"] is True and catalog["containsTicket"] is False
         and catalog["containsLauncher"] is False and catalog["stageRoot"]==target.as_posix(),"STAGE_SCOPE")
    need({p.name for p in target.iterdir()}==set(sets)|{"manifest.json","plan.json"},"STAGE_ROSTER")
    plan=read(target/"plan.json",catalog["planSha256"])
    need(plan==dq["encode"](plans(libraries,assets)),"STAGE_PLAN")
    source_tag="{http://www.pixinsight.com/xdrz}SourceImage"
    for family, originals in sets.items():
        directory=target/family
        flags=directory.lstat().st_file_attributes
        need(not flags&stat.FILE_ATTRIBUTE_REPARSE_POINT
             and {p.name for p in directory.iterdir()}==set(originals),"STAGE_FAMILY_ROSTER")
        for name,original in originals.items():
            path=directory/name
            info=path.lstat()
            need(stat.S_ISREG(info.st_mode) and info.st_nlink==1
                 and not info.st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT,"STAGE_ASSET_SCOPE")
            pin=assets[f"{family}/{name}"]
            mounted=read(path,pin["stagedSha256"])
            need(pin["originalSha256"]==digest(original),"STAGE_ORIGINAL_PIN")
            if name.endswith(".xdrz"):
                a,b=ET.fromstring(original),ET.fromstring(mounted)
                u,v=a.find(source_tag),b.find(source_tag)
                need(u is not None and v is not None and u.text in originals
                     and v.text==(directory/u.text).as_posix(),"STAGE_LINK_CHANGED")
                v.text=u.text
                need(ET.tostring(a)==ET.tostring(b),"STAGE_XDRZ_FIELDS_CHANGED")
            else:
                need(mounted==original,"STAGE_IMAGE_CHANGED")
    return {"assetCount":len(assets),"witnessOperations":8,"scienceOperations":8,
            "planSha256":catalog["planSha256"],"admissionRequested":False,"pixInsightStarted":False}


def test(libraries):
    with tempfile.TemporaryDirectory(prefix="BKL046-Orion-stage-replica-",dir=OUTPUT) as root:
        base=Path(root)
        first,second=(base/name for name in ("left","right"))
        first.mkdir()
        second.mkdir()
        p1=mount_candidate(first,libraries)
        p2=mount_candidate(second,libraries)
        left=verify_candidate(first,libraries,p1)
        right=verify_candidate(second,libraries,p2)
        need(left==right and p1!=p2,"STAGE_REPLICA_COMPARISON")
        rejected={}
        def refusal(name,reason,verify):
            try:
                verify()
            except ValueError as exc:
                need(str(exc)==reason,name+":"+str(exc))
                rejected[name]=reason
            else:
                raise ValueError("STAGE_ACCEPTED_INVALID:"+name)
        refusal("wrongStage","FILE_PIN:manifest.json",lambda:verify_candidate(first,libraries,p2))
        probe=first/"science/phase-5-registered-quiet.xdrz"
        initial=probe.read_bytes()
        probe.write_bytes(initial+b" ")
        refusal("changedSidecar","FILE_PIN:"+probe.name,lambda:verify_candidate(first,libraries,p1))
        probe.write_bytes(initial)
        (first/"ticket.json").write_bytes(b"fixture")
        refusal("prematureTicket","STAGE_ROSTER",lambda:verify_candidate(first,libraries,p1))
        (first/"ticket.json").unlink()
        need(verify_candidate(first,libraries,p1)==left,"STAGE_FINAL_READBACK")
    return {**left,"rejections":rejected,"independentStageRoots":2,"scope":"PREPARED_WITHOUT_ENTRY_OR_TICKET"}


def main():
    mode,target,report=sys.argv[1:]
    libraries=load()
    if mode=="test":
        need(target=="-","TEST_TARGET")
        result=test(libraries)
    elif mode=="stage":
        path=Path(target)
        pin=mount_candidate(path,libraries)
        result={**verify_candidate(path,libraries,pin),"stageManifestSha256":pin,"stage":path.as_posix()}
    else:
        raise ValueError("MODE")
    raw=libraries[1]["encode"](result)
    with Path(report).open("xb") as file:
        file.write(raw)
    print(raw.decode(),end="")


if __name__=="__main__":
    main()
