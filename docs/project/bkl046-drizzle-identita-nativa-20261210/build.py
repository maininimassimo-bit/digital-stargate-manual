"""Rebuild v6 twice with precisely the two native identity changes."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent / "BKL046-Drizzle-Console-Binding-20261210"
FILES = ("peer.cjs", "original_window.cjs")
V6 = "e3f4b0238c60b3483c2d2c492f7899e63346fab88f6831a2d209906661fdc608"


def main():
    baseline = BASE / "build-a/candidate"
    original_bytes = (baseline / "subject.json").read_bytes()
    assert sha256(original_bytes).hexdigest() == V6
    old_subject = json.loads(original_bytes)
    old = old_subject["memberSha256"]
    spec = json.loads((BASE / "protocollo.json").read_bytes())
    assert set(spec["members"]) == set(old)
    assert all(spec[key] == old_subject[key] for key in ("python", "node", "runtimePins", "r4ManifestSha256"))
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
    print(json.dumps({**audit, "previousSubjectSha256": V6, "isolatedNativeIdentityBinding": trials[0],
                      "changedMembers": sorted(expected_changes), "identicalBuilds": True,
                      "runtimePinsUnchanged": subject["runtimePins"] == old_subject["runtimePins"]}, sort_keys=True))


if __name__ == "__main__":
    main()
