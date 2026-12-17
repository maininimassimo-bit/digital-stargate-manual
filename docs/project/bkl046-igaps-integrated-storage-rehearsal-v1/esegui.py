import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import integrazione as prior_test

# Record the exact seal and observation count without changing the fixture lifecycle.
orig = prior_test.prior.receive
out = Path(sys.argv[-2])
def receive(process, expected):
    value = orig(process,expected)
    if expected == "STAGED_UNDER_LIVE_R4":
        value.pop("status")
        target=Path(value.pop("output"))
        value["relativeOutput"]=target.relative_to(out).as_posix()
        with (out/"deposito.json").open("x",encoding="utf-8") as report:
            json.dump(value,report,sort_keys=True,indent=2)
    return value

prior_test.prior.receive=receive
prior_test.main(*(Path(arg) for arg in sys.argv[1:]))
