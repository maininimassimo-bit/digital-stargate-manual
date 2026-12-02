import json, runpy, sys
from pathlib import Path
src, root = map(Path, sys.argv[1:])
module=runpy.run_path(str(src))
_,owner,facts=module["audit"](root)
assert not facts["outputRootExists"],"The test needs an absent production directory."
state=module["COORDINATOR"]/"state"/"active.json"
before=owner.file_sha(state)
checks=[]
for op, request, label in (("bad","1"*64,"BN_OPERATION_INVALID"),
                           ("2"*32,"bad","BN_REQUEST_PIN_INVALID"),
                           ("3"*32,"4"*64,"BN_APPROVED_OUTPUT_ROOT_ABSENT")):
    try:
        module["run_admitted_parent"](root,op,request)
    except ValueError as err:
        assert str(err)==label
        checks.append(label)
    else:
        raise AssertionError(label)
assert owner.file_sha(state)==before
print(json.dumps({**facts,"rejectedBeforeStart":checks,"canonicalActiveSha256":before,
                  "nativeCommandExecuted":False,"admissionRequested":False},indent=2))
