"""Rebuild v5 twice with precisely the four terminal-binding changes."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from zipfile import ZipFile

BASE = Path("O:/BKL046-Drizzle-pacchetto-rilascio-v5")
ROOT = Path(__file__).resolve().parent
FILES = ("provider_enrollment.cjs", "terminal_control.cjs", "peer.cjs", "bkl051-sky-state-review.cjs")
V5 = "204065407e021ab5ae3a302df9a5e0157a8db6fb35227fa0ebcdf8d9ea63a6b2"
RUNTIME = Path(r"C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1130-87-0_26.1130.87.0_x64__3k8sg7r9htsxt\dependencies")
RUNTIME_PINS = {
    "python": ("python/python.exe", "c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d"),
    "node": ("node/bin/node.exe", "b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484"),
}


def main():
    baseline = BASE / "build-a/candidate"
    original_bytes = (baseline / "subject.json").read_bytes()
    assert sha256(original_bytes).hexdigest() == V5
    old = json.loads(original_bytes)["memberSha256"]
    spec = json.loads((BASE / "protocollo.json").read_bytes())
    assert set(spec["members"]) == set(old)
    for role, (relative_path, pin) in RUNTIME_PINS.items():
        file = RUNTIME / relative_path
        assert sha256(file.read_bytes()).hexdigest() == pin, role
        del spec["runtimePins"][spec[role]]
        spec[role] = str(file)
        spec["runtimePins"][str(file)] = pin
    for leaf, pin in old.items():
        file = baseline / leaf
        assert sha256(file.read_bytes()).hexdigest() == pin == spec["members"][leaf]["sha256"], leaf
        spec["members"][leaf]["path"] = str(file)
    for name in FILES:
        file = ROOT / name
        spec["members"]["runtime/" + name] = {"path": str(file), "sha256": sha256(file.read_bytes()).hexdigest()}
    for name in ("misura.py", "misura-runtime.cjs"):
        original = (BASE / name).read_bytes()
        target = ROOT / name
        if target.exists():
            assert target.read_bytes() == original, name
        else:
            with target.open("xb") as stream:
                stream.write(original)
    with (ROOT / "protocollo.json").open("x", encoding="utf-8") as file:
        json.dump(spec, file, sort_keys=True, indent=2)
    for run in ("build-a", "build-b"):
        command = [spec["python"], "-I", "-B", "-S", str(ROOT / "misura.py"), str(ROOT / run)]
        subprocess.run(command, check=True, timeout=60)
    for leaf in ("launcher-candidate.zip", "subject.json", "riepilogo.json"):
        assert (ROOT / "build-a" / leaf).read_bytes() == (ROOT / "build-b" / leaf).read_bytes(), leaf
    candidate = ROOT / "build-a/candidate"
    subject = json.loads((candidate / "subject.json").read_bytes())
    expected_changes = {"runtime/" + name for name in FILES}
    assert {leaf for leaf, pin in subject["memberSha256"].items() if old.get(leaf) != pin} == expected_changes
    assert set(old) <= set(subject["memberSha256"])
    with ZipFile(ROOT / "build-a/launcher-candidate.zip") as packet:
        assert packet.testzip() is None
    trials = []
    for run in ("build-a", "build-b"):
        runtime = ROOT / run / "candidate/runtime"
        script = runtime / "test-console-binding.cjs"
        with script.open("xb") as target:
            target.write((ROOT / "test.cjs").read_bytes())
        try:
            trials.append(json.loads(subprocess.check_output([spec["node"], str(script)], timeout=15)))
        finally:
            script.unlink()
    assert trials[0] == trials[1]
    audit = json.loads((ROOT / "build-a/riepilogo.json").read_bytes())
    print(json.dumps({**audit, "previousSubjectSha256": V5, "isolatedConsoleBinding": trials[0],
                      "changedMembers": sorted(expected_changes), "identicalBuilds": True,
                      "nodeAndPythonPinsUpdated": True, "pixInsightExecutablePinUnchanged": True}, sort_keys=True))


if __name__ == "__main__":
    main()
