"""Run the installed R4 bytes against an isolated state directory."""
from hashlib import sha256
import os
from pathlib import Path
import sys
from types import ModuleType

coordinator, state, operation = sys.argv[1:]
state = Path(state)
if state.name != "state-replica" or state.exists() or not state.is_absolute():
    raise ValueError("REPLICA_STATE_PATH")
if operation != "BKL046_IGAPS_NATIVE_APERTURE_REPLAY_2003_001":
    raise ValueError("REPLICA_OPERATION")
raw = Path(coordinator).read_bytes()
if sha256(raw).hexdigest() != "d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335":
    raise ValueError("REPLICA_R4_PIN")
module = ModuleType("pinned_replica")
exec(compile(raw,coordinator,"exec"),module.__dict__)
sys.exit(module.serve_bound("BKL-046",operation,state,lambda:[],os.getppid))
