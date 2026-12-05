"""Verify the cold Node manifest and generated v343 startup source without a native start."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess as sp
import sys
import os
from time import time_ns

RECEIPT = "b28ecd1919af9730412bdf82efd407890074c12d8b345e3a51601d633be64508"
RESERVATION = "6926b498-e2e1-4213-a5ea-95eb5acf84f1"
NONCE = "51515151515141519151515151515151"
ENTRY = r'''
const assert=require("node:assert/strict"), fs=require("node:fs"), path=require("node:path"), crypto=require("node:crypto");
const [root,work,python]=process.argv.slice(1);
const sha=b=>crypto.createHash("sha256").update(b).digest("hex");
const {canonicalBytes}=require(path.join(root,"launcher","protocollo.cjs"));
const {verify}=require(path.join(root,"launcher","launcher.cjs"));
const claims=path.join(work,"claims"),storage=path.join(work,"storage");
fs.mkdirSync(claims);fs.mkdirSync(storage);
const stat=fs.lstatSync(claims,{bigint:true});
const cfg={schema:"DSG_DECAM_GAIA_PARENT_DEPLOYMENT_V1",host:"DSG-SHARED",
    operation:"BKL046_MARS_DECAM_REFERENCE_DIAGNOSTIC_001",nodePath:process.execPath,nodeSha256:sha(fs.readFileSync(process.execPath)),
    observedUi:{slot:221,imageSha256:"76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943",title:"Fixture",windowClass:"Fixture"},
    storageRoot:storage,bootstrap:"O:\\BKL051-F06-bootstrap-compose-v1\\package",materials:root,
    profile:path.join(root,"riscontro-profilo-candidato.json")};
const deploymentPath=path.join(work,"fixture-deployment.json");
const raw=canonicalBytes(cfg);
fs.writeFileSync(deploymentPath,raw,{flag:"wx"});
const settings={deploymentPath,deploymentSha256:sha(raw),python,pythonSha256:sha(fs.readFileSync(python)),
    claimDirectory:claims,claimIdentity:[stat.dev,stat.ino,stat.birthtimeNs].map(String).join(":")};
const out=verify(settings);
assert.equal(Object.keys(out.manifest.members).length,9);
assert.equal(out.manifest.parentPin,sha(fs.readFileSync(path.join(root,"parent","ingresso.py"))));
assert.throws(()=>verify({...settings,deploymentSha256:"0".repeat(64)}),/GAIA_LAUNCH_FILE_PIN/);
assert.throws(()=>verify({...settings,claimDirectory:path.join(work,"missing")}),/ENOENT/);
console.log(JSON.stringify({parentSha256:out.manifest.parentPin,launcherManifestSha256:out.launcherSha256,
    launcherMembers:9,refused:["wrongDeploymentPin","missingClaimDirectory"]}));
'''


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(raw):
    return sha256(raw).hexdigest()


def verify(root,node,work,report):
    manifest_raw=(root/"riscontro.json").read_bytes()
    require(digest(manifest_raw)==RECEIPT,"WIRING_RECEIPT_PIN")
    manifest=json.loads(manifest_raw)
    for name,pin in manifest["members"].items():
        require(digest((root/name).read_bytes())==pin,"MEMBER_PIN:"+name)
    work.mkdir()
    node_result=sp.run([str(node),"-e",ENTRY,str(root),str(work),sys.executable],
                       check=True,capture_output=True,timeout=15)
    cold=json.loads(node_result.stdout)
    entry=runpy.run_path(str(root/"parent/ingresso.py"))
    life=entry["GaiaQualification"].run.__globals__
    avvio=life["GaiaNativeStart"].start.__globals__
    profile=json.loads((root/"riscontro-profilo-candidato.json").read_bytes())
    materials=json.loads((root/"riscontro-materiali-candidato.json").read_bytes())
    directory=work/"storage"/RESERVATION
    directory.mkdir()
    gaia=tuple((Path(materials["gaiaRoot"])/r["name"]).as_posix() for r in materials["gaiaDr3Sp"])
    armed={"operation":entry["OPERATION"],"descriptorSha256":entry["DESCRIPTOR"],"reservation":RESERVATION,
           "originalParentPid":os.getpid(),"originalParentFiletime":"134407000000000000","session":2,
           "slot":221,"gaiaPaths":gaia,"arguments":tuple(profile["candidateArguments"])}
    prepare=avvio["start_arguments"]
    result=prepare(armed,directory,nonce=NONCE)
    require(result==prepare(armed,directory,nonce=NONCE),"GENERATION_NONDETERMINISTIC")
    expected=tuple((str(avvio["PI"]),*armed["arguments"],"--startup-script="+str(directory/"gaia-startup.js")))
    require(result["argv"]==expected and result["source"].startswith(b"#engine v8\n"),"ARGV_OR_ENGINE")
    require(result["plan"]["bindingSha256"]==digest(avvio["packed"](armed)) and
            result["plan"]["nonce"]==NONCE and result["plan"]["gaiaPaths"]==list(gaia),"SOURCE_SCOPE")
    syntax=work/"syntax-only.cjs"
    with syntax.open("xb") as out:
        out.write(result["source"].split(b"\n",1)[1])
    sp.run([str(node),"--check",str(syntax)],check=True,timeout=10)
    refused=[]

    def reject(name,message,action):
        try:
            action()
        except ValueError as exc:
            require(str(exc)==message,"WRONG_REFUSAL:"+name+":"+str(exc))
        else:
            raise ValueError("ACCEPTED:"+name)
        refused.append(name)

    for name,change in (("slot",{"slot":1}),("descriptor",{"descriptorSha256":"0"*64}),
                         ("registration",{"operation":"OTHER"})):
        reject(name,"GAIA_NATIVE_SCOPE",lambda:prepare(dict(armed,**change),directory,nonce=NONCE))
    reject("wrongNonce","GAIA_NATIVE_SCOPE",lambda:prepare(armed,directory,nonce="x"*32))
    reject("wrongArguments","GAIA_NATIVE_ARMED_PLAN",
           lambda:prepare(dict(armed,arguments=("--new=1",)),directory,nonce=NONCE))
    empty=avvio["GaiaNativeStart"]()
    callbacks=[]
    scope={"action":"START_NATIVE","operation":armed["operation"],"reservation":RESERVATION,
           "session":armed["session"],"slot":221,"bindingSha256":result["plan"]["bindingSha256"],
           "entrySha256":result["sourceSha256"]}
    reject("authorizationDenied","GAIA_NATIVE_AUTHORITY",
           lambda:empty.start(armed=armed,directory=directory,nonce=NONCE,
                 permit=dict(scope,expiresMs=time_ns()//1000000+10000),
                 authenticate_start=lambda *_:False,
                 check_custody=lambda:callbacks.append("custody"),scan_pixinsight=lambda:callbacks.append("scan")))
    reject("attemptConsumed","GAIA_NATIVE_NO_RETRY",
           lambda:empty.start(armed=armed,directory=directory,nonce=NONCE,permit={},
                 authenticate_start=lambda *_:False,check_custody=lambda:None,scan_pixinsight=lambda:[]))
    require(not callbacks and not list(directory.iterdir()),"DENIAL_LEFT_LAUNCH_ARTIFACTS")
    (directory/"fixture-marker").touch(exist_ok=False)
    reject("nonEmptyRequestFolder","GAIA_NATIVE_DIRECTORY_NOT_FRESH",lambda:prepare(armed,directory,nonce=NONCE))
    out={"schema":"BKL046_MARS_DECAM_V343_START_GENERATION_V1","wiringReceiptSha256":RECEIPT,
         "node":cold,"generatorRefusals":refused,"nodeSyntaxVerified":True,
         "sourceSha256":result["sourceSha256"],"bindingSha256":result["plan"]["bindingSha256"],
         "sourceDeterministic":True,"testScopeSynthetic":True,"nativeStarted":False,"canonicalAdmission":False}
    with report.open("x", encoding="utf-8",newline="\n") as f:
        json.dump(out,f,sort_keys=True,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    verify(*(Path(x) for x in sys.argv[1:]))
