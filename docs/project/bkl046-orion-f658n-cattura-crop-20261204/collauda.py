"""Stage pinned Orion inputs and exercise capture on a 33-square replica raster."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
from zipfile import ZipFile

HERE=Path(__file__).parent
ROOT=HERE.parent
N11B=ROOT/"BKL046-N11B-Drizzle-cattura-PJSR-20261204"
ORION=ROOT/"BKL046-Orion-F658N-valutatore-cattura-20261204"
INPUT=ROOT/"BKL046-Orion-F658N-XDRZ-traslazione-20261204/Orione-F658N-XDRZ.zip"


def need(ok,message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def read(path,pin):
    raw=path.read_bytes()
    need(digest(raw)==pin,"FILE_PIN:"+path.name)
    return raw


def encode(obj):
    return (json.dumps(obj,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()


def new(path,raw):
    with path.open("xb") as file:
        file.write(raw)


def rewrite(raw,old,new_value):
    old=old.encode()
    need(raw.count(old)==1,"EXACT_TEMPLATE_ANCHOR:"+old.decode())
    return raw.replace(old,new_value.encode(),1)


def capture_template(raw):
    for old,new_value in (
        ("DSGN11BOfflineReplica","DSGOrionOfflineReplica"),
        ("plan.arms.length !== 32","plan.arms.length !== 8 || plan.scale !== 1"),
        ("p.scale = 2;","p.scale = plan.scale;"),
        ("p.dropShrink = entry.row.pixfrac;","p.dropShrink = .7;"),
        ("        point([left, top], width, height);\n        point([left + geometry.logicalWidth - 1, top + geometry.logicalHeight - 1], width, height);\n",""),
        ("row.pixels, row.geometry","row.pixels, plan.geometry"),
        ('schema: "BKL046_N11B_DRIZZLE_CAPTURE_V1",\n        captureMode: "REPLICA",',
         'schema: "BKL046_ORION_F658N_DRIZZLE_CAPTURE_V1",\n        mode: "REPLICA",'),
        ("archiveSha256: plan.archiveSha256,\n        planSha256: plan.planSha256,",
         "inputArchiveSha256: plan.archiveSha256,\n        inputPlanSha256: plan.planSha256,"),
        ("rejectionAddressing: witness.addressing,","rejectionAddressing: witness.addressing,\n        logicalGrid: plan.logicalGrid,"),
        ("    const observations = plan.arms.map(integrate);",
         """    function verifyFiles() {
        for (const [file, pin] of Object.entries(plan.assets)) {
            const observed = new CryptographicHash(CryptographicHash.SHA256)
                .hash(File.readFile(file)).toHex();
            if (observed !== pin)
                throw Error("ASSET_PIN");
        }
    }
    verifyFiles();
    const observations = plan.arms.map(integrate);
    verifyFiles();"""),
    ):
        if old in ("row.pixels, row.geometry","DSGN11BOfflineReplica"):
            need(raw.count(old.encode())==2,"SAMPLE_GEOMETRY_ANCHORS")
            raw=raw.replace(old.encode(),new_value.encode())
        else:
            raw=rewrite(raw,old,new_value)
    return raw


def stage(scratch,evaluator,reference,inputs,patcher,template):
    data=evaluator["synthetic"](reference)
    archive_pin,plan_pin,oracle_pin=evaluator["identify"](reference)
    witness=dict(status="COMPLETE",mode="SYNTHETIC_WITNESS",addressing="detector",
                 build=1719,width=33,height=33,outputCenterPixel=[16,15])
    witness_pin=digest(encode(witness))
    base=scratch/"assets"
    base.mkdir()
    arms=[]
    assets={}
    for row in data["observations"]:
        meta={k:v for k,v in row.items() if k not in ("values","weights")}
        fit=f'{row["label"]}.xisf'
        path=f'phase-{int(row["phase"]*10)}-{row["mode"]}-{row["label"]}.xdrz'
        fit_raw=inputs[fit]
        path_raw=inputs[path]
        need(digest(fit_raw)==row["sourceSha256"] and digest(path_raw)==row["sidecarSha256"],
             "SOURCE_AND_SIDECAR_PIN")
        image=base/fit
        sidecar=base/path
        staged=patcher(path_raw,fit,image.as_posix())
        if not image.exists():
            new(image,fit_raw)
        need(image.read_bytes()==fit_raw,"SHARED_SOURCE_CHANGED")
        new(sidecar,staged)
        assets[image.as_posix()]=digest(fit_raw)
        assets[sidecar.as_posix()]=digest(staged)
        arms.append({"row":meta,"sidecar":sidecar.as_posix(),"source":image.as_posix()})
    plan=dict(build=1719,scale=1,archiveSha256=archive_pin,planSha256=plan_pin,oracleSha256=oracle_pin,
              witness=witness,witnessSha256=witness_pin,arms=arms,logicalGrid=reference["logicalGrid"],
              geometry=dict(logicalWidth=55,logicalHeight=55,outputCenterPixel=[27,27]),
              assets=assets,output=(scratch/"receipt.json").as_posix())
    plan_raw=encode(plan)
    new(scratch/"plan.json",plan_raw)
    new(scratch/"fixtures.json",encode(data["observations"]))
    new(scratch/"entry.js",template.replace(b"__BOUND_PLAN__",plan_raw))
    return plan,witness_pin


def run(node,scratch,scenario):
    result=subprocess.run([node,str(HERE/"simula.cjs"),str(scratch),scenario],
                          capture_output=True,text=True,encoding="utf-8",timeout=10)
    need(result.returncode==0,scenario+":"+result.stderr)
    return json.loads(result.stdout)


def main():
    node,output=sys.argv[1:]
    evaluation=ORION/"valuta.py"
    read(evaluation,"3311204406f05a92449a2dbb204ab1bddb51f7830794fbe825517b69fd04c11c")
    evaluator=runpy.run_path(str(evaluation))
    shared,reference=evaluator["setup"]()
    tested={name:digest((N11B/name).read_bytes()) for name in ("collauda.py","cattura.js")}
    pinned_capture="ee16807dc9d37661c14865cd568cefe0df729b3cf1a2bc2e096b7f9aea75debf"
    template_raw=read(N11B/"cattura.js",pinned_capture).replace(b"\r\n",b"\n")
    template=capture_template(template_raw)
    read(N11B/"collauda.py","acd22b0b8a5f4ca4415fad3455f9caee1874e531d987f5a4eba78a03f5169092")
    p=runpy.run_path(str(N11B/"collauda.py"))
    package=read(INPUT,reference["inputArchiveSha256"])
    with ZipFile(BytesIO(package)) as z:
        manifest=json.loads(z.read("manifest.json"))
        need(set(z.namelist())==set(manifest)|{"manifest.json"},"INPUT_ROSTER")
        files={name:z.read(name) for name in manifest}
        need(all({"bytes":len(raw),"sha256":digest(raw)}==manifest[name] for name,raw in files.items()),
             "INPUT_MEMBER_PIN")
        need(digest(files["piano-riferimento.json"])==reference["inputPlanSha256"],"INPUT_PLAN_PIN")
    with tempfile.TemporaryDirectory(prefix="BKL046-Orion-capture-") as directory:
        scratch=Path(directory)
        plan,witness=stage(scratch,evaluator,reference,files,p["patch_source"],template)
        scenarios=[run(node,scratch,case) for case in (
            "noReplicaFlag","outsideSample","wrongOrigin","wrongSize","foreignWindow",
            "sourceEdited","sidecarEdited","sidecarEditedDuring","receiptCollision")]
        out=scratch/"receipt.json"
        scenarios.append(run(node,scratch,"success"))
        raw=out.read_bytes()
        comparison=evaluator["evaluate"](raw,shared,reference,"REPLICA",digest(raw),witness)
        need(all(digest(Path(path).read_bytes())==pin for path,pin in plan["assets"].items()),
             "STAGED_CONTENT_CHANGED")
    result={"schema":"BKL046_ORION_F658N_CAPTURE_CROP_REPLICA_V1","sourceDependencies":tested,
            "sourceArchiveSha256":reference["inputArchiveSha256"],"templateSha256":digest(template),
            "physicalFixtureSize":[33,33],"logicalReferenceSize":[55,55],
            "scenarios":scenarios,"comparison":comparison,"nativeExecutions":0,"admissionRequested":False}
    new(Path(output),encode(result))
    print(json.dumps(result,sort_keys=True))


if __name__=="__main__":
    main()
