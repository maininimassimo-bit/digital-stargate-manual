from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
from types import ModuleType

ROOT=Path(__file__).resolve().parent

def load(row,name):
    file=ROOT/row["path"]
    raw=file.read_bytes()
    assert sha256(raw).hexdigest()==row["sha256"]
    m=ModuleType(name)
    m.__file__=str(file)
    sys.modules[name]=m
    exec(compile(raw,str(file),"exec"),m.__dict__)
    return m

def main():
    out,node=sys.argv[1:]
    spec=json.loads((ROOT/"protocollo.json").read_bytes())
    load(spec["modules"]["binding"],"binding")
    stable=load(spec["modules"]["collector"],"collector").read_stable
    render=load(spec["modules"]["render"],"render").render
    prepare=load(spec["modules"]["prepare"],"prepare")
    pins={role:(row["path"],row["sha256"]) for role,row in spec["sources"].items()}
    base=Path("O:/")
    lease=dict(canonicalR4=True,reservation="17d2152d-42ec-4628-a4e9-2a0c4b563cda",
                operation=prepare.OPERATION,parentPid=os.getpid(),parentCreationFiletime="134398481352154997")
    expected=dict(lease,subjectSha256="a"*64,descriptorSha256="b"*64)
    review=dict(subjectSha256=expected["subjectSha256"],operation=prepare.OPERATION,
                arbApproved=True,rqApproved=True,deploymentAuthenticated=True)

    def invoke(folder, selected, before=lambda:review, authority=lambda:lease):
        return prepare.prepare(folder,review,expected,selected,verify_review=before,verify_lease=authority,
                               read_stable=stable,render=render)

    def new():
        return base/("BKL046-Drizzle-pipe-smoke-preparation-test-"+secrets.token_hex(8))

    folder=new()
    launch,config=invoke(folder,pins)
    assert launch["sourceSha256"]==sha256((folder/"drizzle-layout.js").read_bytes()).hexdigest()
    assert config["bindingSha256"]==sha256((folder/"layout-binding.json").read_bytes()).hexdigest()
    assert config["helperSha256"]==sha256((folder/"endpoint.cjs").read_bytes()).hexdigest()
    subprocess.run([node,"--check",str(folder/"endpoint.cjs")],check=True)
    try:
        invoke(folder,pins)
    except FileExistsError:
        assert config["bindingSha256"]==sha256((folder/"layout-binding.json").read_bytes()).hexdigest()
    else:
        raise AssertionError("second preparation accepted")

    config_file=folder/"endpoint-config.json"
    config_file.write_bytes(config_file.read_bytes()+b" ")
    response=subprocess.run([node,str(folder/"endpoint.cjs"),str(folder/"handoff.json"),config["launchNonce"]],
                             capture_output=True,timeout=5)
    assert response.returncode!=0 and b"endpoint config changed" in response.stderr
    assert not (folder/"helper-ready.json").exists()

    attempts=[
        (dict(pins,endpoint=(pins["endpoint"][0],"f"*64)), lambda:review,lambda:lease,"preparation input changed: endpoint"),
        (pins,lambda:dict(review,rqApproved=False),lambda:lease,"exact review required before preparation"),
        (pins,lambda:review,lambda:dict(lease,canonicalR4=False),"original R4 lease required before preparation"),
    ]
    for selected, before, authority, refusal in attempts:
        target=new()
        try:
            invoke(target,selected,before,authority)
        except ValueError as error:
            assert str(error)==refusal and not target.exists()
        else:
            raise AssertionError(refusal)

    report=dict(schema="BKL046_DRIZZLE_NATIVE_STAGING_TEST_V1",cases=["prepare", "collision", "endpoint-config-changed",
        "endpoint-source-changed","rq-missing","noncanonical-lease"],authoritiesSimulated=True,
        canonicalLeaseOpened=False,nativeExecutions=0,scientificClosures=0,admissionRequested=False)
    dest=Path(out)
    dest.mkdir()
    (dest/"riepilogo.json").write_bytes((json.dumps(report,sort_keys=True)+"\n").encode())
    print(json.dumps(report,sort_keys=True))

if __name__=="__main__":
    main()
