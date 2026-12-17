"""Run the byte-pinned coordinator exclusively against the sibling replica."""
from hashlib import sha256
from pathlib import Path
import sys

base = Path(__file__).resolve().parent
state = Path(sys.argv[1]).resolve()
if not state.is_relative_to(base) or state.name != "state":
    raise ValueError("REPLICA_STATE_SCOPE")
raw = (base / "coordinator.py").read_bytes()
if sha256(raw).hexdigest() != "d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335":
    raise ValueError("COORDINATOR_PIN")
env = {"__file__": str(base/"coordinator.py"), "__name__": "photometry_replica"}
exec(compile(raw, env["__file__"], "exec"), env)
with env["original_caller"]() as owner:
    raise SystemExit(env["serve_bound"]("BKL-046", "BKL046_NATIVE_PHOTOMETRY_COMPARISON",
                                        state, lambda: [], owner))
