"""Recover pinned R18 witness evidence while keeping the replica host lock held."""
import base64
from contextlib import ExitStack
import ctypes as ct
from hashlib import sha256
import json
import os
import queue
from pathlib import Path
import subprocess
import sys
import tempfile
import threading

BASE = Path("O:/BKL046-API-probe-R4-Attestazioni-Ripresa-Reale-R18-20261208")
COLLAUDO_PIN = "82d75eafd9d18b1272c2be8a7bba650f1970b9c4690cf3360a3354ea2ed570c3"
BRIDGE_PIN = "a81e2c1304e94c38aae19623779dc9d0a991585d310378e5538e28f30cf2b52b"
NODE = Path(r"C:\Program Files\DSG-MARS-v12-Signer\node.exe")
NODE_PIN = "b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484"
SUPPORT = Path("O:/BKL046-API-probe-R4-Custodia-Avvio-R18-20261208/release_custody.py")
SUPPORT_PIN = "4445af66551a9986cc6cf50af049b63519e9f2fdea2a7054b032e77e553750cd"
RECOVERY = Path("O:/BKL046-API-probe-R4-Recupero-Ripresa-R18-20261208/collauda.py")
RECOVERY_PIN = "d68bb06c0ce9538ee70effd188b9cdcfcf7a8fbb9e551d33bb2c69c49ace8484"
MODES = ("nominal", "intent-before-call", "call-before-receipt", "receipt-before-response")


def require(ok, label):
    if not ok:
        raise ValueError(label)


def sha(raw):
    return sha256(raw).hexdigest()


def exact(path, expected):
    raw = path.read_bytes()
    require(sha(raw) == expected, path.name)
    return raw


def module(path, digest):
    namespace = {"__name__": "pinned_" + path.stem, "__file__": str(path)}
    exec(compile(exact(path, digest), str(path), "exec"), namespace)
    return namespace


def encode(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("ascii") + b"\n"


def canonical(raw, keys):
    value = json.loads(raw)
    require(isinstance(value, dict) and set(value) == keys and encode(value) == raw, "EVIDENCE_ENCODING")
    return value


def new(path, value):
    data = encode(value)
    with path.open("xb") as writer:
        require(writer.write(data) == len(data), "Short publication")
        writer.flush()
        os.fsync(writer.fileno())
    return sha(data)


def evidence_unchanged(root):
    return {folder.name+"/"+path.name:sha(path.read_bytes())
            for folder in (root/"trust", root/"packet", root/"journal", root/"authority", root/"state")
            for path in folder.glob("*.json")}


def produce(root, mode):
    original = module(BASE/"collauda.py", COLLAUDO_PIN)
    crash = module(RECOVERY, RECOVERY_PIN)
    sources = crash["verified_bases"]()
    base = sources[0]
    require(sha(base["CANDIDATE"].read_bytes()) == base["CANDIDATE_SHA"], "R18 candidate")
    api = base["load_api"]()
    bridge = exact(BASE/"bridge.cjs", BRIDGE_PIN).decode("ascii")
    exact(NODE, NODE_PIN)
    original_classifier = original["classifier"]
    anchor = None
    scope = None

    def persist_and_verify(source, request):
        nonlocal anchor, scope
        require(anchor is None and scope is None, "One publication per test reservation")
        # Trust remains a separate input delivered by the fixture controller.
        trust = {key: request[key] for key in ("policy", "policySha256", "expected")}
        require(sha(base64.b64decode(trust["policy"], validate=True)) == trust["policySha256"], "Policy pin")
        anchor = new(root/"trust"/"anchor.json", trust)
        scope = request["expected"]
        bundle = {key:request[key] for key in ("stage", "receipt")}
        new(root/"packet"/"attestazioni.json", bundle)
        if mode == "abrupt-after-publication":
            child_pin = json.loads(base64.b64decode(request["stage"], validate=True))["body"]["process"]
            originals = list((root/"state").glob("*-original.json"))
            require(len(originals) == 1, "Original parent record")
            original_pin = json.loads(originals[0].read_bytes())
            print(json.dumps(dict(anchorSha256=anchor, parentPin=original_pin, childPin=child_pin)), flush=True)
            require(sys.stdin.buffer.readline() == b"interrupt\n", "Crash synchronization")
            os._exit(74)
        return original_classifier(source, request)

    original["classifier"] = persist_and_verify
    item = original["exercise"](crash, *sources, api, bridge, root, "nominal" if mode == "abrupt-after-publication" else mode)
    require(anchor and scope, "Missing authenticated readback")
    print(json.dumps(dict(anchorSha256=anchor, scope=scope, observation=item)), flush=True)


def independently_read(root, expected_anchor):
    exact(NODE, NODE_PIN)
    bridge = exact(BASE/"bridge.cjs", BRIDGE_PIN).decode("ascii")
    api = module(SUPPORT, SUPPORT_PIN)["WindowsFiles"]()
    with ExitStack() as stack:
        for directory in (root, root/"trust", root/"packet", root/"journal", root/"authority"):
            stack.enter_context(api.directory(directory))

        def record(path):
            handle, stream = stack.enter_context(api.reader(path))
            return api.snapshot(handle, stream)[1]

        anchor = record(root/"trust"/"anchor.json")
        require(sha(anchor) == expected_anchor, "TRUST_ANCHOR_SHA")
        trust = canonical(anchor, {"policy", "policySha256", "expected"})
        packets = canonical(record(root/"packet"/"attestazioni.json"), {"stage", "receipt"})
        request = dict(trust, **packets, journal=str(root/"journal"), authority=str(root/"authority"))
        run = subprocess.run([str(NODE), "-e", bridge, "recover"], input=encode(request),
                             capture_output=True, check=True, timeout=15)
        result = json.loads(run.stdout)
        require(result["holdReservation"] is True and result["releaseAllowed"] is False and
                result["resumeAllowed"] is False, "Readback scope")
        return result


def launch(mode, root, value):
    return subprocess.run([sys.executable, "-I", "-S", "-B", str(Path(__file__).resolve()),
                           mode, str(root), value], capture_output=True, timeout=25)


def read_while_locked(root, anchor):
    base = module(RECOVERY, RECOVERY_PIN)["verified_bases"]()[0]
    api = base["load_api"]()
    lock = root/"state"/"host.lock"
    base["expect_busy"](api, lock)
    result = independently_read(root, anchor)
    base["expect_busy"](api, lock)
    return result


def abrupt_suite(root):
    crash = module(RECOVERY, RECOVERY_PIN)
    base = crash["verified_bases"]()[0]
    api = base["load_api"]()
    process = subprocess.Popen([sys.executable, "-I", "-S", "-B", str(Path(__file__).resolve()),
                                "produce", str(root), "abrupt-after-publication"],
                               stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    retained = []
    try:
        replies = queue.Queue(maxsize=1)
        reader = threading.Thread(target=lambda: replies.put(process.stdout.readline()), daemon=True)
        reader.start()
        ready = json.loads(replies.get(timeout=15))
        reader.join(timeout=1)
        parent, child = ready["parentPin"], ready["childPin"]
        for pid, birth in ((parent["pid"], parent["creationFiletime"]), (child["pid"], child["birth"])):
            handle = api.open_process(0x101000, False, pid)
            if not handle:
                raise ct.WinError(ct.get_last_error())
            retained.append(handle)
            require(api.process_identity(handle) == (pid, str(birth)) and api.alive(handle), "Original live identity")
        lock = root/"state"/"host.lock"
        original_lock = tuple(child["lock"])
        base["expect_busy"](api, lock)
        first = evidence_unchanged(root)
        process.communicate(b"interrupt\n", timeout=10)
        require(process.returncode == 74, "Injected controller exit")
        require(all(api.wait(handle, 10000) == 0 for handle in retained), "Fixture job did not stop originals")
        unlocked = launch("read-while-locked", root, ready["anchorSha256"])
        require(unlocked.returncode != 0 and not unlocked.stdout and
                b"Exclusive lock was lost" in unlocked.stderr, "Unlocked read accepted")
        held = api.open(lock, 0xC0000000, 0, 0)
        try:
            require(api.lock_identity(held) == original_lock, "Replacement lock")
            base["expect_busy"](api, lock)
            viewer = launch("read-while-locked", root, ready["anchorSha256"])
            require(viewer.returncode == 0, viewer.stderr.decode("utf8", "replace"))
            outcome = json.loads(viewer.stdout)
            require(outcome == dict(state="RETURN_RECORDED", holdReservation=True,
                                    resumeAllowed=False, releaseAllowed=False), "Fresh read after interruption")
            require(first == evidence_unchanged(root), "Interruption changed retained evidence")
            require(api.lock_identity(held) == original_lock, "Lock identity changed")
            base["expect_busy"](api, lock)
        finally:
            api.close_handle(held)
        base["assert_free"](api, lock, original_lock)
        return dict(case="abrupt-after-publication", injectedControllerExitCode=74,
                    originalParentAndChildExited=True, sameLockReopened=True,
                    originalLockHeldThroughoutReadback=True,
                    independentProcessSawContentionBeforeAndAfterReadback=True,
                    readWithoutLockRefused=True, sameLockReopenableAfterReadback=True,
                    independentReadback=outcome, evidenceFilesUnchanged=True)
    finally:
        if process.poll() is None:
            process.kill()
            process.communicate(timeout=10)
        for handle in retained:
            api.close_handle(handle)
        for stream in (process.stdin, process.stdout, process.stderr):
            stream.close()

def ordinary_suite(output):
    cases = []
    for mode in MODES:
        with tempfile.TemporaryDirectory(prefix="DSG-custody-", dir=output) as temp:
            root = Path(temp).resolve()
            require(root.parent == output.resolve(), "Scratch containment")
            (root/"trust").mkdir()
            (root/"packet").mkdir()
            producer = launch("produce", root, mode)
            require(producer.returncode == 0, producer.stderr.decode("utf8", "replace"))
            saved = json.loads(producer.stdout)
            before = evidence_unchanged(root)
            viewer = launch("read", root, saved["anchorSha256"])
            require(viewer.returncode == 0, viewer.stderr.decode("utf8", "replace"))
            result = json.loads(viewer.stdout)
            require(before == evidence_unchanged(root), "New verifier rewrote evidence")
            expected = "RETURN_RECORDED" if mode in {"nominal", "receipt-before-response"} else \
                       "OUTCOME_UNKNOWN_RETURN_UNATTESTED"
            require(result["state"] == expected, "Unexpected readback")
            wrong_anchor = launch("read", root, "0"*64)
            require(wrong_anchor.returncode != 0 and b"TRUST_ANCHOR_SHA" in wrong_anchor.stderr,
                    "Wrong trust anchor accepted")
            if mode == "nominal":
                evidence = root/"packet"/"attestazioni.json"
                changed = json.loads(evidence.read_bytes())
                changed["receipt"] = changed["stage"]
                evidence.write_bytes(encode(changed))
                rejection = launch("read", root, saved["anchorSha256"])
                require(rejection.returncode != 0 and not rejection.stdout,
                        "Replaced return packet accepted")
            cases.append(dict(case=mode, firstControllerExited=True, resultFromNewProcess=result,
                              verifiedAnchorAndSignedPackets=True, wrongAnchorRejected=True,
                              stagePacketAsReturnRejected=mode == "nominal",
                              historicalWitnessRan=saved["observation"]["independentlyObservedWitnessRan"],
                              retainedRecords=saved["observation"]["retainedRecordsUnchanged"]))
    with tempfile.TemporaryDirectory(prefix="DSG-custody-", dir=output) as temp:
        scratch = Path(temp).resolve()
        require(scratch.parent == output.resolve(), "Scratch containment")
        (scratch/"trust").mkdir()
        (scratch/"packet").mkdir()
        abrupt = abrupt_suite(scratch)
    print(json.dumps(dict(schema="BKL046_R18_SIGNED_EVIDENCE_LOCKED_RECOVERY_V1", cases=cases,
                          abruptCase=abrupt,
                          fixtureAuthorityOnly=True, abruptControllerExitTested=True,
                          powerLossTested=False, canonicalRegistryAccesses=0,
                          nativeAdmissionRequested=False, pixInsightStarted=False,
                          productionQualified=False),
                     sort_keys=True, indent=2))


if __name__ == "__main__":


    require(os.environ.get("COMPUTERNAME", "").upper() == "DSG-SHARED", "Wrong host")
    if len(sys.argv) == 1:
        ordinary_suite(Path(__file__).resolve().parent)
    else:
        phase, directory, value = sys.argv[1:]
        location = Path(directory).resolve(strict=True)
        require(location.parent == Path(__file__).resolve().parent and location.name.startswith("DSG-custody-"),
                "Scratch containment")
        if phase == "produce":
            produce(location, value)
        elif phase == "read":
            print(json.dumps(independently_read(location, value)))
        else:
            require(phase == "read-while-locked", "Unknown phase")
            print(json.dumps(read_while_locked(location, value)))
