"""Recover pinned R18 witness evidence while keeping the replica host lock held."""
import base64
from contextlib import ExitStack
import ctypes as ct
from ctypes import wintypes as w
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
    child_pin = None

    def persist_and_verify(source, request):
        nonlocal anchor, scope, child_pin
        require(anchor is None and scope is None, "One publication per test reservation")
        # Trust remains a separate input delivered by the fixture controller.
        trust = {key: request[key] for key in ("policy", "policySha256", "expected")}
        require(sha(base64.b64decode(trust["policy"], validate=True)) == trust["policySha256"], "Policy pin")
        anchor = new(root/"trust"/"anchor.json", trust)
        scope = request["expected"]
        bundle = {key:request[key] for key in ("stage", "receipt")}
        new(root/"packet"/"attestazioni.json", bundle)
        child_pin = json.loads(base64.b64decode(request["stage"], validate=True))["body"]["process"]
        if mode == "abrupt-after-publication":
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
    print(json.dumps(dict(anchorSha256=anchor, scope=scope, observation=item, childPin=child_pin)), flush=True)


def independently_read(root, expected_anchor, expected_lock):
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
        stage = json.loads(base64.b64decode(packets["stage"], validate=True))
        require(tuple(stage["body"]["process"]["lock"]) == expected_lock, "SIGNED_LOCK_IDENTITY")
        require(result["holdReservation"] is True and result["releaseAllowed"] is False and
                result["resumeAllowed"] is False, "Readback scope")
        return result


def launch(mode, root, value):
    return subprocess.run([sys.executable, "-I", "-S", "-B", str(Path(__file__).resolve()),
                           mode, str(root), value], capture_output=True, timeout=25)


def run_reader(root, anchor, api, handle, expected, *, rights=0x100081,
               sender=None, sender_source=None):
    info = subprocess.STARTUPINFO()
    inherited = None
    if handle is not None:
        candidate = ct.c_void_p()
        if not api.duplicate(api.current(), handle, api.current(), ct.byref(candidate), rights, True, 0):
            raise ct.WinError(ct.get_last_error())
        inherited = candidate.value
        info.lpAttributeList = {"handle_list": [inherited]}
    try:
        pid, birth = sender if sender is not None else api.process_identity(api.current())
        original = sender_source if sender_source is not None else handle
        return subprocess.run([sys.executable, "-I", "-S", "-B", str(Path(__file__).resolve()),
                               "read", str(root), anchor, str(inherited or 0), *expected,
                               str(pid), birth, str(original or 0)],
                              capture_output=True, timeout=25, startupinfo=info, close_fds=True)
    finally:
        if inherited is not None:
            api.close_handle(inherited)


def require_data_access(api, handle):
    read_file = api.bind(ct.WinDLL("kernel32", use_last_error=True).ReadFile,
                         [w.HANDLE, ct.c_void_p, w.DWORD, ct.POINTER(w.DWORD), ct.c_void_p], w.BOOL)
    amount = w.DWORD()
    buffer = ct.create_string_buffer(1)
    ok = read_file(handle, buffer, 1, ct.byref(amount), None)
    require(ok or ct.get_last_error() == 38, "LEASE_DATA_READ_REQUIRED")
    require(amount.value == 0, "REPLICA_LOCK_NOT_EMPTY")


def require_exclusive_sharing(api, path):
    for access in (0x80000000, 0x40000000, 0x10000):
        try:
            probe = api.open(path, access, 7, 0)
        except OSError as error:
            require(error.winerror == 32, f"LEASE_PROBE_ERROR_{error.winerror}")
        else:
            api.close_handle(probe)
            raise ValueError("LEASE_SHARING_COMPATIBLE")


def sender_process(api, expected):
    require(expected[0] == os.getppid(), "READER_SENDER_PARENT_PID")
    handle = api.open_process(0x101040, False, expected[0])
    if not handle:
        raise ct.WinError(ct.get_last_error())
    try:
        require(api.process_identity(handle) == expected and api.alive(handle), "READER_SENDER_IDENTITY")
        return handle
    except BaseException:
        api.close_handle(handle)
        raise


def verify_sender_object(api, process, expected, source, inherited):
    require(api.process_identity(process) == expected and api.alive(process), "READER_SENDER_IDENTITY")
    copy = w.HANDLE()
    if not api.duplicate(process, source, api.current(), ct.byref(copy), 0x80, False, 0):
        raise ct.WinError(ct.get_last_error())
    try:
        api.require_private(copy)
        compare = api.bind(ct.WinDLL("Kernelbase", use_last_error=True).CompareObjectHandles,
                           [w.HANDLE, w.HANDLE], w.BOOL)
        require(compare(copy, inherited), "READER_SENDER_HANDLE_OBJECT")
    finally:
        api.close_handle(copy)


def read_while_locked(root, anchor, handle, expected, sender, source):
    require(handle != 0, "LEASE_HANDLE_REQUIRED")
    os.set_handle_inheritable(handle, False)
    base = module(RECOVERY, RECOVERY_PIN)["verified_bases"]()[0]
    api = base["load_api"]()
    lock = root/"state"/"host.lock"
    process = None
    try:
        api.require_private(handle)
        require(api.lock_identity(handle) == expected, "LEASE_HANDLE_IDENTITY")
        process = sender_process(api, sender)
        verify_sender_object(api, process, sender, source, handle)
        require_data_access(api, handle)
        require_exclusive_sharing(api, lock)
        result = independently_read(root, anchor, expected)
        require(api.lock_identity(handle) == expected, "LEASE_HANDLE_CHANGED")
        require_exclusive_sharing(api, lock)
        verify_sender_object(api, process, sender, source, handle)
        return result
    finally:
        if process is not None:
            api.close_handle(process)
        api.close_handle(handle)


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
        unlocked = run_reader(root, ready["anchorSha256"], api, None, original_lock)
        require(unlocked.returncode != 0 and not unlocked.stdout and
                b"LEASE_HANDLE_REQUIRED" in unlocked.stderr, "Unlocked read accepted")
        shared = api.open(lock, 0x80000000, 7, 0)
        try:
            nonexclusive = run_reader(root, ready["anchorSha256"], api, shared, original_lock)
            require(nonexclusive.returncode != 0 and not nonexclusive.stdout and
                    b"LEASE_SHARING_COMPATIBLE" in nonexclusive.stderr, "Shared data handle accepted")
        finally:
            api.close_handle(shared)
        held = api.open(lock, 0xC0000000, 0, 0)
        try:
            require(api.lock_identity(held) == original_lock, "Replacement lock")
            base["expect_busy"](api, lock)
            missing = run_reader(root, ready["anchorSha256"], api, None, original_lock)
            require(missing.returncode != 0 and not missing.stdout and
                    b"LEASE_HANDLE_REQUIRED" in missing.stderr, "Contention without transferred handle")
            with api.reader(root/"trust"/"anchor.json") as (other_handle, _):
                wrong = run_reader(root, ready["anchorSha256"], api, other_handle, original_lock)
                require(wrong.returncode != 0 and not wrong.stdout and
                        b"LEASE_HANDLE_IDENTITY" in wrong.stderr, "Other file handle accepted")
            attributes_only = api.open(lock, 0x80, 7, 0)
            try:
                metadata = run_reader(root, ready["anchorSha256"], api, attributes_only, original_lock, rights=0x80)
                require(metadata.returncode != 0 and not metadata.stdout and
                        b"LEASE_DATA_READ_REQUIRED" in metadata.stderr, "Metadata alias accepted under contention")
                substituted = run_reader(root, ready["anchorSha256"], api, held, original_lock,
                                         sender_source=attributes_only)
                require(substituted.returncode != 0 and not substituted.stdout and
                        b"READER_SENDER_HANDLE_OBJECT" in substituted.stderr, "Other object with same FileId accepted")
            finally:
                api.close_handle(attributes_only)
            pid, birth = api.process_identity(api.current())
            forged = run_reader(root, ready["anchorSha256"], api, held, original_lock,
                                sender=(pid, str(int(birth)+1)))
            require(forged.returncode != 0 and not forged.stdout and
                    b"READER_SENDER_IDENTITY" in forged.stderr, "Forged sender birth accepted")
            unrelated = run_reader(root, ready["anchorSha256"], api, held, original_lock,
                                   sender=(parent["pid"], str(parent["creationFiletime"])))
            require(unrelated.returncode != 0 and not unrelated.stdout and
                    b"READER_SENDER_PARENT_PID" in unrelated.stderr, "Unrelated sender PID accepted")
            viewer = run_reader(root, ready["anchorSha256"], api, held, original_lock)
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
                    readWithoutLockRefused=True, contentionWithoutHandleRejected=True,
                    otherFileHandleRejected=True, sharedDataHandleRejected=True,
                    metadataAliasUnderContentionRejected=True,
                    independentOpenOfSameFileRejectedAsSenderSource=True,
                    alteredSenderCreationTimeRejected=True, unrelatedSenderPidRejected=True,
                    originalSenderKernelHandleComparedBeforeAndAfter=True,
                    readWriteAndDeleteSharingDeniedToIndependentOpen=True,
                    transferredHandleIdentityAndSignedStageMatched=True, sameLockReopenableAfterReadback=True,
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
    base = module(RECOVERY, RECOVERY_PIN)["verified_bases"]()[0]
    api = base["load_api"]()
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
            expected_lock = tuple(saved["childPin"]["lock"])
            held = api.open(root/"state"/"host.lock", 0xC0000000, 0, 0)
            try:
                require(api.lock_identity(held) == expected_lock, "Replacement lock")
                viewer = run_reader(root, saved["anchorSha256"], api, held, expected_lock)
                require(viewer.returncode == 0, viewer.stderr.decode("utf8", "replace"))
                result = json.loads(viewer.stdout)
                require(before == evidence_unchanged(root), "New verifier rewrote evidence")
                expected = "RETURN_RECORDED" if mode in {"nominal", "receipt-before-response"} else \
                           "OUTCOME_UNKNOWN_RETURN_UNATTESTED"
                require(result["state"] == expected, "Unexpected readback")
                wrong_anchor = run_reader(root, "0"*64, api, held, expected_lock)
                require(wrong_anchor.returncode != 0 and b"TRUST_ANCHOR_SHA" in wrong_anchor.stderr,
                        "Wrong trust anchor accepted")
                if mode == "nominal":
                    evidence = root/"packet"/"attestazioni.json"
                    changed = json.loads(evidence.read_bytes())
                    changed["receipt"] = changed["stage"]
                    evidence.write_bytes(encode(changed))
                    rejection = run_reader(root, saved["anchorSha256"], api, held, expected_lock)
                    require(rejection.returncode != 0 and not rejection.stdout,
                            "Replaced return packet accepted")
            finally:
                api.close_handle(held)
            cases.append(dict(case=mode, firstControllerExited=True, resultFromNewProcess=result,
                              verifiedAnchorAndSignedPackets=True, transferredHandleIdentityAndSignedStageMatched=True,
                              originalSenderKernelHandleComparedBeforeAndAfter=True, wrongAnchorRejected=True,
                              stagePacketAsReturnRejected=mode == "nominal",
                              historicalWitnessRan=saved["observation"]["independentlyObservedWitnessRan"],
                              retainedRecords=saved["observation"]["retainedRecordsUnchanged"]))
    with tempfile.TemporaryDirectory(prefix="DSG-custody-", dir=output) as temp:
        scratch = Path(temp).resolve()
        require(scratch.parent == output.resolve(), "Scratch containment")
        (scratch/"trust").mkdir()
        (scratch/"packet").mkdir()
        abrupt = abrupt_suite(scratch)
    print(json.dumps(dict(schema="BKL046_R18_SIGNED_EVIDENCE_SENDER_BOUND_RECOVERY_V1", cases=cases,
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
        phase, directory, value, *extra = sys.argv[1:]
        location = Path(directory).resolve(strict=True)
        require(location.parent == Path(__file__).resolve().parent and location.name.startswith("DSG-custody-"),
                "Scratch containment")
        if phase == "produce":
            require(not extra, "Unexpected producer arguments")
            produce(location, value)
        else:
            require(phase == "read" and len(extra) == 6, "LEASE_HANDLE_CONTEXT")
            print(json.dumps(read_while_locked(location, value, int(extra[0]), tuple(extra[1:3]),
                                               (int(extra[3]), extra[4]), int(extra[5]))))
