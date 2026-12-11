import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lease_server

coordinator, helpers, witness, state = map(Path, sys.argv[1:])
assert state.name == "state-replica"
assert helpers == Path(__file__).resolve().parent
try:
    lease_server.serve(coordinator,helpers,witness,state)
except (ValueError,OSError) as error:
    lease_server.write(dict(seq=1,ok=False,code=str(error)[:240]))
    raise SystemExit(1)
