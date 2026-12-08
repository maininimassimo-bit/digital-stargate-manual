"""Run exact R4 guardian source with the Qt witness registry only."""
from hashlib import sha256
import os
from pathlib import Path
import re
import sys

state, mode, source = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
root = state.parent
if not (os.environ.get("COMPUTERNAME", "").upper() == "DSG-SHARED" and mode == "ordinary" and
        state.name == "state" and root.parent == Path("O:/") and
        re.fullmatch(r"BKL046-R3-QtReplica-[a-f0-9]{24}", root.name) and state.resolve(strict=True) == state and
        source == Path(__file__).parent / "coordinator-fixture.py" and source.resolve(strict=True) == source):
    raise ValueError("ZTF_QT_GUARDIAN_ISOLATED_STATE")
raw = source.read_bytes()
if sha256(raw).hexdigest() != "d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335":
    raise ValueError("ZTF_QT_GUARDIAN_SOURCE_PIN")
namespace = {"__file__": str(source), "__name__": "r4_qt_replica"}
exec(compile(raw, str(source), "exec"), namespace)
with namespace["original_caller"]() as live:
    raise SystemExit(namespace["serve_bound"]("BKL-046", "BKL046_MARS_ZTF_ORIENTATION_ONLY", state, lambda: [], live))
