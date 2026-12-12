import ast
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys


HERE = Path(__file__).parent
PLAN = "331625e591ace89172fde7def1acc03783c2fc68a522f2c915c8d360fa03f132"
ROOT = HERE.parent
PAYLOAD = HERE / "payload"
COMMISSION = ROOT / "BKL046-MARS-PJSR-commissioning-v375"


def digest(data):
    return sha256(data).hexdigest()


def read(path, pin):
    raw = path.read_bytes()
    if digest(raw) != pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def save(path, data):
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError(f"Staged file differs: {path.name}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as file:
        file.write(data)


def report(destination):
    plan = json.loads(read(HERE / "protocollo.json", PLAN))
    installed = Path(plan["controlPath"])
    assert not installed.exists(), "Use a separate verification when the service is installed."
    targets = {}
    manifest = json.loads(read(COMMISSION / "commissioning-manifest.json", plan["runtimeManifest"]))
    entries = {item["path"]: item for item in manifest["files"]}
    runtime = {}
    for rel in ("runtime/node/node.exe", "runtime/python/python.exe"):
        tracked = entries[rel]
        payload = COMMISSION / "payload" / rel
        raw = read(payload, tracked["sha256"])
        assert len(raw) == tracked["bytes"]
        runtime[rel] = tracked["sha256"]
    for source, target, sha in plan["files"]:
        data = read(ROOT / source, sha)
        if target == "service/workload.py":
            old, new = (plan[key].encode() for key in ("oldWorkerPin", "workerPin"))
            assert data.count(old) == 1 and new not in data
            data = data.replace(old, new)
        save(PAYLOAD / target, data)
        targets[target] = digest(data)
    assert targets["service/broker_worker.cjs"] == plan["workerPin"]
    host = (PAYLOAD / "service/host_servizio.py").read_text(encoding="utf-8")
    assert 'provider.prepare(CONTROL,config["serviceSid"],config["workerPolicySha256"])' in host
    worker = (PAYLOAD / "service/broker_worker.cjs").read_bytes()
    for target, pin in targets.items():
        if target.startswith("BKL046-") and target.endswith(("broker.cjs", "autorita.cjs", "chiave.cjs", "claim_ledger.py")):
            assert target.encode() in worker and pin.encode() in worker
    syntax = ast.parse((PAYLOAD / "service/workload.py").read_text(encoding="utf-8"))
    wrappers = [node.value.value for node in ast.walk(syntax) if isinstance(node, ast.Assign)
                and any(isinstance(target, ast.Name) and target.id == "wrapper" for target in node.targets)]
    assert len(wrappers) == 1
    wrapper, = wrappers
    node = COMMISSION / "payload/runtime/node/node.exe"
    python = COMMISSION / "payload/runtime/python/python.exe"
    cases = []
    worker_file = PAYLOAD / "service/broker_worker.cjs"
    sample = {"challenge": "0"*32, "operatorPid": 1234, "permit": "eA==", "request": {"action": "ACQUIRE"}}
    wrong_action = {**sample, "request": {"action": "RELEASE"}}
    state = Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state")
    prior = {f.name: digest(f.read_bytes()) for f in state.glob("active.json")}
    assert prior.get("active.json") == "8928901db1f608b24d46a610f5707625073d586c0977b2129ccfc5321fe64a5a"
    for label, packet, pid, condition in (
        ("wrongPeerPid", canonical(sample), 1235, "PJSR_WORKER_PACKET_SCOPE"),
        ("wrongAction", canonical(wrong_action), 1234, "PJSR_WORKER_PACKET_SCOPE"),
        ("noncanonical", canonical(sample) + b"\n", 1234, "PJSR_WORKER_PACKET_SCOPE"),
        ("canonicalOutsideService", canonical(sample), 1234, "PJSR_WORKER_LOCATION")
    ):
        argv = [str(node), "-e", wrapper, str(worker_file), b64encode(worker).decode(), str(pid), "0"*64]
        result = subprocess.run(argv, input=packet, capture_output=True, timeout=8, cwd=PAYLOAD)
        assert result.returncode != 0 and not result.stdout
        assert condition.encode() in result.stderr, result.stderr.decode(errors="replace")
        cases.append({"scenario": label, "rejectedWith": condition})
    result = subprocess.run([str(python), "-I", "-S", "-B", str(PAYLOAD/"service/host_servizio.py"), "0"*64],
                            capture_output=True, timeout=8)
    assert result.returncode == 13 and not result.stdout and result.stderr.strip() == b"PJSR_SERVICE_TOKEN"
    cases.append({"scenario": "hostStartedInOrdinarySession", "rejectedWith": "PJSR_SERVICE_TOKEN"})
    after = {f.name: digest(f.read_bytes()) for f in state.glob("active.json")}
    assert after == prior and not installed.exists()
    output = {"schema": "BKL046_MARS_PJSR_SERVICE_SOURCE_RESULT_V1", "planSha256": PLAN,
              "pinnedSources": targets, "verifiedRuntimeBinaries": runtime, "cases": cases,
              "canonicalActiveSha256": prior["active.json"], "serviceInstalled": False,
              "admissionRequested": False, "signatureIssued": False, "pixInsightStarted": False,
              "remaining": ["SCM probe under actual service token", "protected worker policy and DPAPI key",
                            "reviewed production installation and native end-to-end admission"]}
    save(Path(destination), (json.dumps(output, sort_keys=True, indent=2, allow_nan=False) + "\n").encode())
    print(json.dumps({"sources": len(targets), "cases": cases}), flush=True)


if __name__ == "__main__":
    report(sys.argv[1])
