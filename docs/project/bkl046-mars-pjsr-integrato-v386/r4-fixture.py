"""Run exact installed R4 guardian logic with a fresh local fixture registry."""
from hashlib import sha256
from pathlib import Path
import sys
import types

state = Path(sys.argv[1])
anchor = Path(__file__).parent
if (state.parent.parent != anchor or state.name not in {"r4-fixture-state","r4-fixture-failure"} or state.exists()
        or not state.parent.name.startswith("tmp")):
    raise ValueError("R4_TEST_STATE_ONLY")
source = Path(r"K:\DigitalStarGate\pixinsight-coordination-20261114-r1\coordinator.py")
raw = source.read_bytes()
pin = "d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335"
if sha256(raw).hexdigest() != pin:
    raise ValueError("R4_INSTALLED_CODE_CHANGED")
module = types.ModuleType("installed_r4")
module.__file__ = str(source)
sys.modules[module.__name__] = module
exec(compile(raw, str(source), "exec"), module.__dict__)
if len(sys.argv)>2 and sys.argv[2]=="lostReleaseResponse":
    from builtins import print as emit
    def omit_release(value,*args,**kwargs):
        if '"status": "LEASE_RELEASED"' not in value:
            emit(value,*args,**kwargs)
    module.print=omit_release
raise SystemExit(module.serve("BKL-046", "BKL046_MARS_PJSR_PIPE_WITNESS_DSG_SHARED_1719_001", state=state))


