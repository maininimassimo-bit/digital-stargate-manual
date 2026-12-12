import copy
from hashlib import sha256
import json
from pathlib import Path
import sys

from preflight import read_checked, verify_current, R4, OPERATION, inspect

live=json.loads(read_checked(R4/"CURRENT.json"))
verify_current(live)
for key,value in (("identityProtocol","LEGACY"),("sharedState","O:/test"),
                  ("participants",["BKL-051"]),("manifestSha256","0"*64)):
    bad=copy.deepcopy(live)
    bad[key]=value
    try:
        verify_current(bad)
    except ValueError as exc:
        assert str(exc)=="PJSR_PREFLIGHT_CURRENT_SCOPE",exc
    else:
        raise AssertionError(key)
out=inspect()
assert out["guardianCandidateArgs"][-6:]==["--milestone","BKL-046","--operation",OPERATION,
                                          "--guardian","--identity-v2"]
assert not out["admissionRequested"] and not out["pixInsightStarted"]
assert ("R4_ACTIVE_RESERVATION_PRESENT" in out["preflightBlockers"])==(out["activeReservation"] is not None)
out["alteredCurrentFieldsRejected"]=["identityProtocol","sharedState","participants","manifestSha256"]
raw=(json.dumps(out,sort_keys=True,indent=2)+"\n").encode()
with Path(sys.argv[1]).open("xb") as file:
    file.write(raw)
print(sha256(raw).hexdigest())
