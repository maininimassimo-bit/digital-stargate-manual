"""Read the same V2 fixture plans through the candidate Python package."""
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


root=Path(__file__).parent.resolve()
stage=Path(sys.argv[1]).resolve(strict=True)
pins=json.loads((root/"riscontro.json").read_bytes())
loader=runpy.run_path(str(stage/"carica_scm.py"))
manifest=(stage/"manifest-scm.json").read_bytes()
assert sha256(manifest).hexdigest()=="f8558e2e31c69abbb20a08ea2ee5e0fef9a25801b947fbc6947160337cceecd6"
service_raw=(root/"fixture/service.json").read_bytes()
interactive=(root/"fixture/interactive.json").read_bytes()
assert sha256(service_raw).hexdigest()==pins["servicePlanSha256"]
assert sha256(interactive).hexdigest()==pins["interactivePlanSha256"]
with loader["open_package"](stage,sha256(manifest).hexdigest()) as count:
    from dispatcher_sonda import parse_service_plan
    from ingresso_interattivo import parse_plan,ROLE_KEYS
    service=parse_service_plan(service_raw)
    plan=parse_plan(interactive,service["interactivePlanSha256"],"ZTF_ORIENTATION_INTERACTIVE_PLAN_V2",ROLE_KEYS)
    assert sha256(b64decode(plan["r4Proposal"],validate=True)).hexdigest()==plan["r4ProposalSha256"]
    try:
        parse_plan(interactive+b" ",service["interactivePlanSha256"],
                   "ZTF_ORIENTATION_INTERACTIVE_PLAN_V2",ROLE_KEYS)
    except ValueError as exc:
        assert str(exc)=="ZTF_INTERACTIVE_PLAN_PIN"
    else:
        raise AssertionError("Altered bytes accepted")
print(json.dumps(dict(packageMembers=count,realServicePlanParser=True,realInteractivePlanParser=True,
                      alteredPlanRejected=True,serviceStarted=False,admissionRequested=False),sort_keys=True))

