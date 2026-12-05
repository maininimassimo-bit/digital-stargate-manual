from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
from types import ModuleType,SimpleNamespace

ROOT=Path(__file__).resolve().parent

def digest(value):
    return sha256(value).hexdigest()

def load(row,name):
    file=ROOT/row["path"]
    raw=file.read_bytes()
    assert digest(raw)==row["sha256"]
    module=ModuleType(name)
    module.__file__=str(file)
    sys.modules[name]=module
    exec(compile(raw,str(file),"exec"),module.__dict__)
    return module

def main():
    out,node=map(Path,sys.argv[1:])
    out.mkdir()
    spec=json.loads((ROOT/"protocollo.json").read_bytes())
    for leaf,pin in spec["pins"].items():
        assert digest((ROOT/leaf).read_bytes())==pin
    parent=load({"path":"padre.py","sha256":spec["pins"]["padre.py"]},"parent")
    stage=json.loads(Path(spec["stage"]["path"]).read_bytes())
    assert digest(Path(spec["stage"]["path"]).read_bytes())==spec["stage"]["sha256"]
    stage_root=Path(spec["stage"]["path"]).parent
    mods={}
    for name in ("binding","collector","render","prepare"):
        item=stage["modules"][name]
        mods[name]=load(dict(item,path=str(stage_root/item["path"])),name)
    manifest=spec["manifestSha256"]
    operation="BKL046_DRIZZLE_LAYOUT_DSG_SHARED_001"
    subject=dict(operation=operation,providerSha256="b"*64,r4ManifestSha256=manifest,
                  sources=stage["sources"],python=sys.executable,helpers=str(Path(mods["collector"].__file__).parent),
                  runtimePins={str(node):spec["nodeSha256"]})
    file=out/"subject.json"
    raw=json.dumps(subject).encode()
    file.write_bytes(raw)
    subject_sha=digest(raw)
    trust=subprocess.check_output([str(node),str(ROOT/"fixture.cjs"),str(out),manifest,subject_sha],
                                  creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
    verifier=Path(spec["verifier"]["path"])
    policy=dict(subjectFile=str(file),subjectSha256=subject_sha,providerSha256=subject["providerSha256"],
                r4ManifestSha256=manifest,trustSha256=trust,reviewDirectory=str(out),
                nodeSha256=spec["nodeSha256"],verifierSha256=spec["verifier"]["sha256"])
    evidence=dict(reservation="17d2152d-42ec-4628-a4e9-2a0c4b563cda",parentPid=os.getpid(),
                  parentCreationFiletime="134398481352154997",operation=operation,canonicalR4=True)
    expected=dict(evidence,subjectSha256=subject_sha,descriptorSha256="c"*64)

    def exercise(scenario):
        directory=Path("O:/")/("BKL046-Drizzle-pipe-smoke-parent-test-"+secrets.token_hex(8))
        calls=[]

        @contextmanager
        def observe(*args):
            calls.append("admission")
            if scenario=="lease-refusal":
                raise ValueError("fixture R4 refusal")
            yield lambda:evidence
            calls.append("left-admission")

        def launch(folder, request, **kwargs):
            calls.append("checked-candidate")
            assert request["sourceSha256"]==digest((folder/"drizzle-layout.js").read_bytes())
            assert kwargs["observe_lease"]()["reservation"]==evidence["reservation"]
            if scenario=="altered-endpoint":
                target=folder/"endpoint-config.json"
                target.write_bytes(target.read_bytes()+b" ")
            assert kwargs["verify_runtime"]()
            calls.append("creation-placeholder")
            return "fixture-process"

        def supervise(process,folder,prepared,config,**kwargs):
            assert process=="fixture-process" and kwargs["observe_lease"]()==evidence
            assert config["bindingSha256"]==digest((folder/"layout-binding.json").read_bytes())
            calls.append("supervised")
            return "done"

        assembly=dict(mods,admission=SimpleNamespace(canonical_authority=observe,PINS={"MANIFEST-R4.json":manifest}),
                      r4=SimpleNamespace(toolhelp=None,scan_pixinsight=None),
                      launcher=SimpleNamespace(start_owned_layout=launch),
                      session=SimpleNamespace(supervise_layout=supervise))
        assembly["collector"].ProcessObservers=lambda _:object()
        try:
            outcome=parent.run_original_parent(directory,expected,policy,modules=assembly,node=node,
                                               verifier=verifier,observe_console=None)
        except ValueError as error:
            wanted={
                "lease-refusal":("fixture R4 refusal",["admission"]),
                "altered-endpoint":("parent dependency pin differs",["admission","checked-candidate"]),
                "tampered-rq":("signed launcher authority unavailable",[]),
            }
            assert (str(error),calls)==wanted[scenario]
            assert directory.exists()==(scenario=="altered-endpoint")
            return
        assert scenario=="success" and outcome=="done"
        assert calls==["admission","checked-candidate","creation-placeholder","supervised","left-admission"]

    for scenario in ("success","lease-refusal","altered-endpoint"):
        exercise(scenario)
    receipt=out/"RQ.json"
    packet=json.loads(receipt.read_bytes())
    packet["body"]["issuedMs"]-=1
    receipt.write_text(json.dumps(packet),encoding="utf-8")
    exercise("tampered-rq")
    report=dict(schema="BKL046_DRIZZLE_INTEGRATED_PARENT_TEST_V1",stagingActual=True,
                authoritySignaturesTestOnly=True,canonicalAuthoritySimulated=True,
                nativeExecutions=0,scientificClosures=0,admissionRequested=False,
                scenarios=["success","lease-refusal","altered-endpoint","tampered-rq"])
    (out/"riepilogo.json").write_bytes((json.dumps(report,sort_keys=True)+"\n").encode())
    print(json.dumps(report,sort_keys=True))

if __name__=="__main__":
    main()
