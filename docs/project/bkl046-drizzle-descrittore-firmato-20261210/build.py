"""Rebuild v8 twice with the signed layout descriptor."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent / "BKL046-Drizzle-Provider-Vincolo-Sessione-20261210"
FILES = tuple("runtime/" + name for name in ("autorita.cjs", "operatore.cjs", "provider_enrollment.cjs",
    "readiness_wire.cjs", "padre.py", "bootstrap.py", "ricevuta.py")) + ("authority/layout-descriptor.json",)
V8 = "b1fde3c3f3d83024e8979ced93e35966e2d91d0b640a646cd9928e7dbcba043d"


def main():
    baseline = BASE / "build-a/candidate"
    original_bytes = (baseline / "subject.json").read_bytes()
    assert sha256(original_bytes).hexdigest() == V8
    old_subject = json.loads(original_bytes)
    old = old_subject["memberSha256"]
    spec = json.loads((BASE / "protocollo.json").read_bytes())
    assert set(spec["members"]) == set(old)
    assert all(spec[key] == old_subject[key] for key in ("python", "node", "runtimePins", "r4ManifestSha256"))
    for leaf, pin in old.items():
        file = baseline / leaf
        assert sha256(file.read_bytes()).hexdigest() == pin == spec["members"][leaf]["sha256"], leaf
        spec["members"][leaf]["path"] = str(file)
    for leaf in FILES:
        file = ROOT / Path(leaf).name
        spec["members"][leaf] = {"path": str(file), "sha256": sha256(file.read_bytes()).hexdigest()}
    baseline_audit = subprocess.check_output([spec["node"], str(ROOT / "test.cjs"), str(baseline), "v8"], timeout=15)
    assert json.loads(baseline_audit)["substitutedPolicyDescriptorAccepted"]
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
    expected_changes = set(FILES)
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
    print(json.dumps({**audit, "previousSubjectSha256": V8, "baselineAudit": json.loads(baseline_audit),
                      "descriptorAuthorityFixture": trials[0],
                      "changedMembers": sorted(expected_changes), "identicalBuilds": True,
                      "runtimePinsUnchanged": subject["runtimePins"] == old_subject["runtimePins"]}, sort_keys=True))


if __name__ == "__main__":
    main()
