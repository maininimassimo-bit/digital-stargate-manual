"""Read the exact receipt and console line emitted by the PJSR API fixture."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import ModuleType

ROOT = Path(__file__).resolve().parent


def load(spec, name):
    row = spec["pins"][name]
    path = ROOT / row["path"]
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == row["sha256"], path
    module = ModuleType(name)
    module.__file__ = str(path)
    sys.modules[name] = module
    exec(compile(raw, str(path), "exec"), module.__dict__)
    return module


def main():
    spec = json.loads((ROOT / "protocollo.json").read_bytes())
    load(spec, "binding")
    stable = load(spec, "collector").read_stable
    marker = load(spec, "terminale_console").terminal_pin
    output = Path(sys.argv[1])
    assert output.parent == ROOT and output.name in {"prova", "replay"}
    evidence = output / "success-receipt"
    transcript = (evidence / "console.log").read_text(encoding="ascii")
    raw = (evidence / "terminal.json").read_bytes()
    expected = json.loads(raw)
    live = lambda: expected["generation"]
    assert marker(transcript, evidence, expected, live, stable) == sha256(raw).hexdigest()
    failures = {
        "duplicate": (transcript + transcript, expected, live, "expected one exact terminal marker"),
        "foreign": (transcript, dict(expected, reservation="foreign"), live,
                    "terminal marker belongs to a different request"),
        "bytes-changed": (transcript.replace(sha256(raw).hexdigest(), "f" * 64), expected, live,
                          "terminal marker does not match receipt bytes"),
        "authority-gone": (transcript, expected, lambda: "0" * 64,
                           "original authority changed before terminal readback"),
    }
    for line, binding, verify_live, wanted in failures.values():
        try:
            marker(line, evidence, binding, verify_live, stable)
        except ValueError as error:
            assert str(error) == wanted
        else:
            raise AssertionError(wanted)
    pjsr = json.loads((output / "pjsr.json").read_bytes())
    report = dict(schema="BKL046_DRIZZLE_LAYOUT_TERMINAL_PUBLICATION_TEST_V1", pjsr=pjsr,
                  terminalSha256=sha256(raw).hexdigest(), nativeExecutions=0, scientificClosures=0,
                  admissionRequested=False, consoleRefusals=sorted(failures))
    (output / "riepilogo.json").write_bytes((json.dumps(report, sort_keys=True) + "\n").encode())


if __name__ == "__main__":
    main()
