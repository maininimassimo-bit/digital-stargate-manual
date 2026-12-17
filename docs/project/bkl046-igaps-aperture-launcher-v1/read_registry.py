"""Read canonical R4 evidence for the operator without requesting admission."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import ModuleType

ROOT = Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1")
HERE = Path(__file__).resolve().parent
PINS = {
    "guardian_binding.py": "baced3404c75a45fbb0d8a515c170ad78a018150152a990f08a57015233c9a52",
    "collect_guardian_binding.py": "8773c1643fd6aa56083e068856ff3b7f6f3bb01278e533002658fd955a197315",
}


def load(name):
    path = HERE / name
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != PINS[name]:
        raise ValueError("IGAPS_REGISTRY_MODULE_PIN")
    module = ModuleType(path.stem)
    module.__file__ = str(path)
    sys.modules[path.stem] = module
    exec(compile(raw, str(path), "exec"), module.__dict__)
    return module


def observe(state, ack, collector, toolhelp):
    active = collector.record(collector.read_stable(state / "active.json")[0],
                              collector.ACTIVE_FIELDS)
    result = collector.collect(state, ack, active["coordinatorPid"], toolhelp)
    if active["reservation"] != result["reservation"]:
        raise ValueError("IGAPS_REGISTRY_RESERVATION_MOVED")
    return result


if __name__ == "__main__":
    raw = sys.stdin.buffer.read(4097)
    if not 0 < len(raw) <= 4096:
        raise ValueError("IGAPS_REGISTRY_INPUT_SIZE")
    load("guardian_binding.py")
    collector = load("collect_guardian_binding.py")
    ack = collector.record(raw, {"status", "pid", "creationFiletime", "callerPid"})
    result = observe(ROOT / "state", ack, collector, collector.coordinator_module().toolhelp)
    print(json.dumps(result, separators=(",", ":")))
