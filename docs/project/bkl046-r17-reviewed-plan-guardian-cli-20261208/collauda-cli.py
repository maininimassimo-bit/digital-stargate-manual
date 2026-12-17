from hashlib import sha256
import json
from pathlib import Path
import sys
from contextlib import contextmanager
import uuid

root=Path(__file__).resolve().parent
file=root/"comune/coordinator.py"
ns={"__name__":"fixture"}
exec(compile(file.read_bytes(),str(file),"exec"),ns)
raw=(root/"PIANO-PROPOSTO.txt").read_bytes()
assert sha256(raw).hexdigest()==ns["JOB_PLAN_SHA256"] and len(raw)==ns["JOB_PLAN_BYTES"]
seen=[]
def would_serve(milestone,operation,**kwargs):
    seen.append((milestone,operation,kwargs))
ns["serve"]=would_serve
results={}
@contextmanager
def scratch():
    folder=Path(ns["JOB_PLAN_TREE"])/("job-plan-cases-"+uuid.uuid4().hex)
    folder.mkdir()
    try:
        yield folder
    finally:
        project=folder/"project"
        (project/"OPERATION-PLAN.txt").unlink(missing_ok=True)
        project.rmdir()
        folder.rmdir()

with scratch() as tmp:
    project=Path(tmp)/"project"
    project.mkdir()
    plan=project/"OPERATION-PLAN.txt"
    plan.write_bytes(raw)
    plan_args=["--job-plan-v1",plan.as_posix(),ns["JOB_PLAN_SHA256"],str(len(raw))]
    custody=["--launch-custody-v1","--archive-root-id-v1","1:1"]
    operation="a"*32
    for name,milestone,args,expected in [
        ("ok","BKL-051",custody+plan_args,None),
        ("legacy","BKL-049",[],None),
        ("missing_plan","BKL-051",custody,"GUARDIAN_JOB_REVIEWED_PLAN_REQUIRED"),
        ("missing_archive","BKL-051",["--launch-custody-v1"]+plan_args,"GUARDIAN_JOB_REQUIRES_SCOPED_ARCHIVE"),
        ("foreign_milestone","BKL-049",custody+plan_args,"GUARDIAN_ARCHIVE_MODE_SCOPE"),
        ("wrong_path","BKL-051",custody+plan_args[:1]+["O:/outside/project/OPERATION-PLAN.txt"]+plan_args[2:],
         "GUARDIAN_JOB_REVIEWED_PLAN_REQUIRED"),
        ("unreviewed_digest","BKL-051",custody+plan_args[:2]+["b"*64]+plan_args[3:],"GUARDIAN_JOB_REVIEWED_PLAN_REQUIRED"),
        ("altered_bytes","BKL-051",custody+plan_args,"REVIEWED_PLAN_PIN"),
    ]:
        if name=="altered_bytes":
            plan.write_bytes(raw.replace(b"seconds=3600",b"seconds=3599",1))
        sys.argv=[str(file),"--milestone",milestone,"--operation",operation,"--guardian","--identity-v2",*args]
        seen.clear()
        try:
            ns["main"]()
        except ValueError as error:
            assert str(error)==expected and seen==[],(name,str(error))
        else:
            assert expected is None and len(seen)==1 and seen[0][:2]==(milestone,operation)
            assert callable(seen[0][2].get("execution_factory")) is (name=="ok")
        results[name]=dict(dispatched=bool(seen),error=expected)
print(json.dumps(dict(schema="BKL046_R17_JOB_PLAN_CLI_PRELEASE_V1",cases=results,actualLeaseCreated=False),sort_keys=True))
