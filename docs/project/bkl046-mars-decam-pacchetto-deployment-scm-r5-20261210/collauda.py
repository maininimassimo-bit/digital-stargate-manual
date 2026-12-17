"""Qualify the extracted DECam deployment package without registering a service."""
from io import BytesIO
import json
from pathlib import Path
import runpy
import subprocess
import tempfile
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parent
API = runpy.run_path(str(ROOT/"pacchetto.py"))
PYTHON, NODE = (Path(API["EXTERNAL"][i][0]) for i in (0,1))
CURRENT_PIN = "64a4a5a89aa192478f54d124b3fc209d7af18e7ea2d24a9fabff3c3f05820ef2"
ZIP_PIN = "71ce5d761482638fc2565cc53fcc8fc9c25c1cadbb19d11bbedb3c0856f32720"


def refusal(action, reason):
    try:
        action()
    except ValueError as error:
        assert str(error).startswith(reason), str(error)
    else:
        raise AssertionError(reason)


def launched(executable, *args):
    result = subprocess.run([executable,*args],stdin=subprocess.DEVNULL,capture_output=True,timeout=12)
    return result.returncode,result.stdout,result.stderr


def altered(members):
    output=BytesIO()
    with ZipFile(output,"w") as archive:
        for name,raw in members.items():
            archive.writestr(name,raw)
    return output.getvalue()


def extract(archive):
    with ZipFile(BytesIO(archive)) as bundle:
        return {name:bundle.read(name) for name in bundle.namelist()}


def install_replica(root,members):
    for name,raw in members.items():
        target = root.joinpath(*name.split("/"))
        target.parent.mkdir(parents=True,exist_ok=True)
        with target.open("xb") as file:
            file.write(raw)


def exercise(root,members,marker):
    install_replica(root,members)
    dispatcher=root/API["ENTRY"]
    code,out,err=launched(PYTHON,"-I","-S","-B",dispatcher,"a"*64,"b"*64)
    assert (code,out,err.strip())==(13,b"",b"DECAM_DEPLOYMENT_DISPATCH_INSTALLATION")
    issuer=root/(API["PREFIX"]+"Mandato-SCM-R5-20261210")/"mandato.cjs"
    code,out,err=launched(NODE,"-e","console.log(JSON.stringify(require(process.argv[1]).packagePins()))",issuer)
    assert code==0,err
    pins=json.loads(out)
    assert pins["runtimeSha256"]=="df2aa14bf30e68b1524da194e25d57120dfcf64c78c818599b7f5a8c091d67e6"
    assert pins["observerManifestSha256"]=="97efa967b9f5a3a5a09dea197e9e21590a5f3f50bb1045200f4d076da89c43de"
    proof=root/(API["PREFIX"]+"Attestazione-Servizio-R5-20261210")/"attestazione-servizio.py"
    code,out,err=launched(PYTHON,"-I","-S","-B",proof)
    assert code==0,err
    trust=json.loads(out)
    assert trust["trustSha256"]=="fb77a6a007f3f49f12832c0d36aec1c01fc5c2e852b8373f0cddb59a4b313906"
    assert trust["status"] in ("PENDING_OWNER_ATTESTATION","ATTESTED")
    assert trust["admissionRequested"] is False
    assert (root/"manifest.json").read_bytes()==marker
    return trust["status"]


if __name__=="__main__":
    API["verify_external"]()
    manifest = (ROOT/"manifest-runtime.json").read_bytes()
    archive = (ROOT/"deployment-runtime.zip").read_bytes()
    assert API["digest"](manifest)==CURRENT_PIN
    assert API["digest"](archive)==ZIP_PIN
    assert (manifest,archive)==API["build"](ROOT.parent)
    members=extract(archive)
    target=API["ENTRY"]
    refusal(lambda:API["verify"](manifest,altered({**members,target:members[target]+b"\n"})),
            "DECAM_DEPLOYMENT_PACKAGE_CONTENT")
    refusal(lambda:API["verify"](manifest,altered({**members,"../extra":b"x"})),
            "DECAM_DEPLOYMENT_PACKAGE_MEMBERS")
    missing={name:raw for name,raw in members.items() if name!=target}
    refusal(lambda:API["verify"](manifest,altered(missing)),"DECAM_DEPLOYMENT_PACKAGE_MEMBERS")
    with tempfile.TemporaryDirectory(prefix="decam-deployment-runtime-") as lab:
        state = exercise(Path(lab),members,manifest)
    print(json.dumps({"runtimeMembers":API["verify"](manifest,archive),"externalPins":len(API["EXTERNAL"]),
                      "manifestSha256":CURRENT_PIN,"archiveSha256":ZIP_PIN,"byteIdenticalRebuild":True,
                      "tamperedMemberRefused":True,"extraPathRefused":True,"missingMemberRefused":True,
                      "ordinaryEntryRefused":True,"operatorPinsReadInReplica":True,"liveGithubInReplica":state,
                      "scmChanged":False,"canonicalAdmissionRequested":False,"pixInsightStarted":False},indent=2))