"""Use real NTFS evidence and an independent Windows process observation in a fixture."""
from base64 import b64decode
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
CANDIDATE = ROOT / "build-a/candidate"
SUBJECT = "c611e97fe608e00da6918f66950ba2c3106fb6c70cdaa029a49198dde5acd279"
manifest = json.loads((CANDIDATE / "subject.json").read_bytes())["memberSha256"]
for member in ("runtime/ricevuta.py", "runtime/ispeziona.py"):
    assert sha256((CANDIDATE / member).read_bytes()).hexdigest() == manifest[member]
READER = run_path(str(CANDIDATE / "runtime/ricevuta.py"))
PROCESS = run_path(str(CANDIDATE / "runtime/ispeziona.py"))["inspect"]
FIXTURE = ROOT.parent / "BKL046-Drizzle-Identita-Nativa-20261210/DrizzleConsoleWitness.exe"
EXE_PIN = "280e88f7af9a40d24db603f15a8815f878c291e38e20e2420b9b769c33543850"
OPERATION = READER["OPERATION"]
RESERVATION = "649cace1-3343-4c89-8867-56af16c5a219"
GENERATION = "b" * 64


def digest(raw):
    return sha256(raw).hexdigest()


def publish(directory, leaf, row):
    value = json.dumps(row, sort_keys=True).encode()
    (directory / leaf).write_bytes(value)
    return digest(value)


def evidence(directory, child):
    descriptor, nonce = manifest["authority/layout-descriptor.json"], "d" * 64
    parent, guardian = 9000, 9001
    helper = 9002 if child["pid"] != 9002 else 9003
    planned = {"operation": OPERATION, "reservation": RESERVATION, "subjectSha256": SUBJECT,
               "descriptorSha256": descriptor, "launchNonce": nonce,
               "parentPid": parent, "parentCreationFiletime": "134409000000000000"}
    binding = publish(directory, "layout-binding.json", planned)
    helper_pin = publish(directory, "helper-ready.json", {"schema": "BKL046_LAYOUT_HELPER_READY_V1",
        "nonce": nonce, "pid": helper, "parentPid": child["pid"]})
    transport = {"reservation": RESERVATION, "pid": child["pid"], "creationFiletime": child["creationFiletime"],
                 "descriptorSha256": descriptor, "bindingSha256": binding}
    helper_facts = {"helperPid": helper, "helperCreationFiletime": "134410000000000001"}
    authority = {**helper_facts, "operation": OPERATION, "reservation": RESERVATION, "operatorPid": 8999,
                 "guardianPid": guardian, "pid": parent, "creationFiletime": planned["parentCreationFiletime"],
                 "peerPid": child["pid"], "peerCreationFiletime": child["creationFiletime"],
                 "activeSha256": "e" * 64, "originalSha256": "f" * 64}
    handoff = publish(directory, "handoff.json", {"schema": "BKL046_DRIZZLE_LAYOUT_HELPER_HANDOFF_V1",
        "scope": "CANONICAL_LAYOUT_ONLY", "binding": transport, "output": str(directory / "output"),
        "context": {"binding": {**transport, "peerPid": child["pid"], **helper_facts, "helperReadySha256": helper_pin},
                    "authorityBinding": authority}})
    publish(directory, "handoff.claim.json", {"schema": "BKL046_HANDOFF_CONSUMED_V1",
        "handoffSha256": handoff, "reservation": RESERVATION, "helperPid": helper, "generation": GENERATION})
    layout = bytes.fromhex("0000803f000000800000003e")
    (directory / "output").mkdir()
    (directory / "output/layout.f32le").write_bytes(layout)
    context = {**helper_facts, "reservation": RESERVATION, "descriptorSha256": descriptor,
               "bindingSha256": binding, "childPid": child["pid"], "childCreationFiletime": child["creationFiletime"],
               "generation": GENERATION, "helperReadySha256": helper_pin, "handoffSha256": handoff}
    receipt = publish(directory, "terminal.json", {**context, "schema": "BKL046_PIPE_LAYOUT_NATIVE_SMOKE_RECEIPT_V2",
        "layout": {"bytes": len(layout), "sha256": digest(layout)}, "helperExitCode": 0, "drizzleIntegrationCalls": 0,
        "scientificAcceptance": False, "releaseAuthorized": False})
    log = ("DSG_BKL046_DRIZZLE_LAYOUT_TERMINAL_V2 " + " ".join((RESERVATION, descriptor, binding, receipt))).encode()
    (directory / "terminal-console-native.bin").write_bytes(log)
    publish(directory, "terminal-ready.json", {"reservation": RESERVATION, "descriptorSha256": descriptor,
        "receiptSha256": receipt, "nativeConsoleSha256": digest(log)})
    return context, authority, receipt


def refuse(action, reason):
    try:
        action()
    except ValueError as error:
        assert reason in str(error), str(error)
    else:
        raise AssertionError("altered proof accepted")


def fixture(directory, identity):
    expected, expected_authority, expected_receipt = evidence(directory, identity)
    live = {"reservation": RESERVATION, "operation": OPERATION, "generation": GENERATION}

    def lease(authority):
        assert authority == expected_authority
        return live.copy()

    def collect(check=lease, inspector=None):
        return READER["collect"](directory, CANDIDATE, SUBJECT, identity["session"], FIXTURE, EXE_PIN,
                                 check, process_reader=inspector)

    observed = collect()
    assert observed["identity"] == identity and observed["context"] == expected
    assert observed["receiptSha256"] == digest(b64decode(observed["receiptBase64"])) == expected_receipt

    def change_file(leaf, change, error):
        target = directory / leaf
        original = target.read_bytes()
        try:
            target.write_bytes(change(original))
            refuse(collect, error)
        finally:
            target.write_bytes(original)

    change_file("terminal.json", lambda value: value + b"\n", "native readiness does not bind")
    change_file("helper-ready.json", lambda value: value + b"\n", "helper ancestry or handoff differs")
    change_file("output/layout.f32le", lambda _: b"_" * 12, "layout evidence differs")
    change_file("layout-binding.json",
                lambda raw: raw.replace(manifest["authority/layout-descriptor.json"].encode(), b"0" * 64),
                "independent descriptor differs")

    calls = 0
    def lost_lease(authority):
        nonlocal calls
        calls += 1
        valid = lease(authority)
        return valid if calls == 1 else {**valid, "generation": "0" * 64}

    refuse(lambda: collect(lost_lease), "independent reservation changed")
    receipt = directory / "terminal.json"
    original_receipt = receipt.read_bytes()
    def mutate(*args):
        observation = PROCESS(*args)
        receipt.write_bytes(original_receipt + b" ")
        return observation
    try:
        refuse(lambda: collect(inspector=mutate), "terminal receipt digest changed")
    finally:
        receipt.write_bytes(original_receipt)
    assert collect()["receiptSha256"] == expected_receipt


def main():
    assert digest(FIXTURE.read_bytes()) == EXE_PIN
    with TemporaryDirectory(prefix="BKL046-Drizzle-pipe-smoke-") as raw:
        directory = Path(raw).resolve()
        marker = directory / "marcatore.txt"
        marker.write_text("Testimone BKL-046", encoding="utf-8")
        with subprocess.Popen([str(FIXTURE), str(marker)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              text=True, encoding="utf-8") as child:
            with ThreadPoolExecutor(max_workers=1) as pool:
                try:
                    hwnd, pid, session, birth, thread = pool.submit(child.stdout.readline).result(timeout=8).strip().split("|")
                    identity = dict(pid=int(pid), creationFiletime=birth, session=int(session),
                                    thread=int(thread), hwnd=int(hwnd))
                    assert identity["pid"] == child.pid and identity["session"] > 0
                    fixture(directory, identity)
                finally:
                    if child.poll() is None:
                        child.stdin.write("stop\n")
                        child.stdin.flush()
                    assert child.wait(timeout=8) == 0
    print(json.dumps({"schema": "BKL046_DRIZZLE_LIVE_WINDOW_AND_RECEIPT_PROOF_V1",
        "session": int(session), "windowsObservationReal": True, "receiptAndLayoutOnNtfs": True,
        "receiptAndContextBound": True, "alteredOrLostEvidenceRejected": 6, "isolatedLeaseFixture": True,
        "canonicalRegistryAccessed": False, "pixInsightStarted": False, "admissionRequested": False}, sort_keys=True))


if __name__ == "__main__":
    main()
