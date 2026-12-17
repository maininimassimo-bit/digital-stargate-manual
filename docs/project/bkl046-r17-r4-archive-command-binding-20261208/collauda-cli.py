from pathlib import Path
import json
import sys
import tempfile

root=Path(__file__).resolve().parent
file=root/"candidato/coordinator.py"
ns={"__name__":"fixture"}
exec(compile(file.read_bytes(),str(file),"exec"),ns)
seen=[]
live=ns["serve"]
ns["serve"]=lambda *args,**kwargs:seen.append((args,kwargs))
operation="a"*32
base=["--guardian","--identity-v2","--operation",operation]
args=[
    ("legacy_BKL046",["--milestone","BKL-046"],None),
    ("legacy_BKL049",["--milestone","BKL-049"],None),
    ("legacy_BKL051",["--milestone","BKL-051","--launch-custody-v1"],None),
    ("missing_handoff",["--milestone","BKL-051","--archive-root-id-v1","1:1"],"GUARDIAN_ARCHIVE_MODE_SCOPE"),
    ("foreign_milestone",["--milestone","BKL-049","--launch-custody-v1","--archive-root-id-v1","1:1"],"GUARDIAN_ARCHIVE_MODE_SCOPE"),
    ("invalid_identity",["--milestone","BKL-051","--launch-custody-v1","--archive-root-id-v1","1:0"],"ARCHIVE_RELEASE_ROOT_PIN"),
]
result={}
for key,params,expected in args:
    sys.argv=[str(file),*base,*params]
    seen.clear()
    try:
        ns["main"]()
    except ValueError as exc:
        assert str(exc)==expected and not seen
    else:
        assert expected is None and len(seen)==1 and "archive_root" not in seen[0][1]
    result[key]=dict(dispatched=bool(seen),error=expected)

ns["serve"]=live
with tempfile.TemporaryDirectory(dir=r"O:\dsg-shared-runtime-v3",prefix="DSG-archive-admission-") as tmp:
    folder=Path(tmp)
    (folder/"archive").mkdir()
    (folder/"state").mkdir()
    calls=[]
    class ForbiddenLease:
        def __init__(self,*args,**kwargs):
            calls.append("lease")
            raise AssertionError("Invalid archive pin reached the lease")
    ns["Lease"]=ForbiddenLease
    try:
        ns["serve_bound"]("BKL-051",operation,folder/"state",None,None,share_launch_custody=True,
                          archive_root=folder/"archive",archive_pin="1:1")
    except RuntimeError as exc:
        assert str(exc)=="ARCHIVE_RELEASE_ROOT_MISMATCH"
    else:
        raise AssertionError("Unexpected archive root accepted")
    assert not calls and not list((folder/"state").iterdir())
    result["wrong_root_before_admission"]=dict(dispatched=False,error="ARCHIVE_RELEASE_ROOT_MISMATCH")
print(json.dumps(result,sort_keys=True))
