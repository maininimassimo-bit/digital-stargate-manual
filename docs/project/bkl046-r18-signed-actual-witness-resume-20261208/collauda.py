"""Join real R18 witness returns to separate signing and verification processes."""
import base64
from hashlib import sha256
import json
import os
from pathlib import Path
import queue
import subprocess
import tempfile
import threading
import uuid

PREVIOUS = Path("O:/BKL046-API-probe-R4-Recupero-Ripresa-R18-20261208/collauda.py")
PREVIOUS_PIN = "d68bb06c0ce9538ee70effd188b9cdcfcf7a8fbb9e551d33bb2c69c49ace8484"
NODE = Path(r"C:\Program Files\DSG-MARS-v12-Signer\node.exe")
NODE_PIN = "b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484"
BRIDGE_PIN = "a81e2c1304e94c38aae19623779dc9d0a991585d310378e5538e28f30cf2b52b"
SCOPE = "R18_READ_ONLY_RESUME_RECOVERY"

EVIDENCE = """
def file_pin(api, path):
    with api.reader(path) as (handle, stream):
        _,data=api.snapshot(handle,stream)
        volume, ident=api.identity(handle)
        return dict(id=[str(volume),ident.hex()],sha256=sha256(data).hexdigest())

def dir_id(api, path):
    with api.directory(path) as handle:
        volume,ident=api.identity(handle)
        return [str(volume),ident.hex()]
"""

STAGE = """                    authority=state.parent/"authority"
                    dirs=dict(journal=dir_id(api,journal),authority=dir_id(api,authority))
                    intent=file_pin(api,journal/"consumed.json")
                    assert intent["sha256"]==intent_sha
                    staged=dict(schema="R18_STAGED_RESUME_ANCHOR_V1",pin=must_match,
                                journalId=dirs["journal"],intentId=intent["id"])
                    stage_file=authority/"staged.json"
                    durable_new(stage_file,wire(staged))
                    emit(dict(checkpoint="stage",directories=dirs,stage=file_pin(api,stage_file),
                              intentId=intent["id"]))
                    assert line()=={"stageSigned":True}
"""
RETURN = """                    seal=file_pin(api,journal/"resume-returned.json")
                    emit(dict(checkpoint="return",seal=seal,previousSuspendCount=count))
                    assert line()=={"returnSigned":True}
"""


def require(value, detail):
    if not value:
        raise AssertionError(detail)


def sha(raw):
    return sha256(raw).hexdigest()


def exact(path, digest):
    raw = path.read_bytes()
    require(sha(raw) == digest, f"Source pin {path.name}")
    return raw


def once(source, old, new):
    require(source.count(old) == 1, "Guardian insertion point")
    return source.replace(old, new)


class Signer:
    def __init__(self, bridge, role):
        self.role = role
        self.process = subprocess.Popen([str(NODE), "-e", bridge, "sign", role],
                                        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        stderr=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW)
        header_queue = queue.Queue(maxsize=1)
        reader = threading.Thread(target=lambda: header_queue.put(self.process.stdout.readline()), daemon=True)
        reader.start()
        try:
            header = json.loads(header_queue.get(timeout=10))
        except BaseException:
            self.process.kill()
            self.close()
            raise
        reader.join(timeout=1)
        require(header["role"] == role, "Signer role")
        self.public = header["publicSpki"]

    def sign(self, document):
        output, error = self.process.communicate(json.dumps(document).encode("ascii") + b"\n", timeout=10)
        require(self.process.returncode == 0, error.decode("utf8", "replace"))
        envelope = output.decode("ascii").strip()
        require(bool(envelope) and b'"signature"' in base64.b64decode(envelope, validate=True), self.role)
        return envelope

    def close(self):
        if self.process.poll() is None:
            self.process.communicate(timeout=10)
        self.process.stdin.close()
        self.process.stdout.close()
        self.process.stderr.close()


def package(value):
    return base64.b64encode(json.dumps(value, sort_keys=True,
        separators=(",", ":"), allow_nan=False).encode("ascii")).decode("ascii")


def signed_context(pin):
    return dict(bootId="173", nonce=uuid.uuid4().hex, operation="BKL046_R18_RESUME_FIXTURE",
                planSha256=PREVIOUS_PIN, reservation=pin["reservation"])


def classifier(bridge, request):
    operation = subprocess.run([str(NODE), "-e", bridge, "recover"], input=json.dumps(request).encode("ascii"),
                               capture_output=True, check=True, timeout=15)
    return json.loads(operation.stdout)


def checkpoint_script(crash, base, last):
    code = crash["code_for_guardian"](base, last)
    code = once(code, '                    assert intent_sha is not None\n',
                '                    assert intent_sha is not None\n'+STAGE)
    code = once(code, '                    returned(journal,intent_sha,count)\n',
                '                    returned(journal,intent_sha,count)\n'+RETURN)
    return EVIDENCE + code


def exercise(crash, base, previous, suspended, last, api, bridge, scratch, mode):
    state, journal, authority = (scratch / leaf for leaf in ("state", "journal", "authority"))
    for directory in (state, journal, authority):
        directory.mkdir()
    lock = state / "host.lock"
    lock.touch(exist_ok=False)
    identity = base["lock_identity"](api, lock)
    job = suspended["FixtureJob"](api)
    guardian = None
    parent = None
    child = None
    stage_signer = None
    return_signer = None
    try:
        stage_signer = Signer(bridge, "STAGE_AUTHORITY")
        return_signer = Signer(bridge, "RETURN_AUTHORITY")
        require(stage_signer.process.pid != return_signer.process.pid, "Independent signer processes")
        policy = dict(protocol="BKL046_R18_EVIDENCE_POLICY_V1", scope=SCOPE,
                      stagePublic=stage_signer.public, returnPublic=return_signer.public)
        policy_raw = package(policy)
        policy_pin = sha(base64.b64decode(policy_raw))
        guardian = base["Actor"](checkpoint_script(crash, base, last), str(base["CANDIDATE"]),
                                 base["CANDIDATE_SHA"], str(state), mode)
        ready = guardian.receive()
        parent, pin = crash["stage"](base, previous, last, api, job, guardian, scratch, ready, identity, mode)
        child = api.open_process(0x101000, False, pin["pid"])
        if not child:
            raise OSError("Original witness unavailable")
        require(api.process_identity(child) == (pin["pid"], pin["birth"]), "Witness identity")
        job.verify_member(child)
        require(api.alive(child) and not (scratch / "witness.json").exists(), "Initially suspended")
        before = crash["hashes_at"](state)
        require(len(before) == 3 and "active.json" in before, "Expected retained records")
        parent.send({"transfer": True})
        handoff = parent.receive()
        require(handoff["sourceClosed"] is True, "Source thread handle must be closed")
        guardian.send(dict(pin=pin, handoff=handoff))
        require(guardian.receive() == {"accepted": True}, "Thread binding")
        context = signed_context(pin)
        request = {"resume": ready["reservation"]}
        guardian.send(request)
        require(guardian.receive() == {"checkpoint": "request-verified"}, "Resume request verified")
        guardian.send({"commit": True})

        first = guardian.receive()
        require(first.pop("checkpoint") == "stage" and not (scratch / "witness.json").exists(),
                "Stage before system call")
        process = {key: pin[key] for key in ("pid", "birth", "tid", "lock")}
        stage = stage_signer.sign(dict(first, protocol="BKL046_R18_SIGNED_STAGE_V1",
                                      scope=SCOPE, role="STAGE_AUTHORITY", context=context, process=process))
        guardian.send({"stageSigned": True})
        receipt = None
        confirmed = mode in {"nominal", "receipt-before-response"}
        if confirmed:
            returned = guardian.receive()
            require(returned["checkpoint"] == "return" and returned["previousSuspendCount"] == 1,
                    "Actual syscall return observation")
            receipt = return_signer.sign(dict(protocol="BKL046_R18_SIGNED_RETURN_V1", scope=SCOPE,
                role="RETURN_AUTHORITY", context=context,
                stageSha256=sha(base64.b64decode(stage)), seal=returned["seal"]))
            guardian.send({"returnSigned": True})
        if mode == "nominal":
            require(guardian.receive() == {"resumedByCustodian": True, "resumeCalls": 1}, "Custodian reply")
            guardian.send(request)
            require(guardian.receive() == {"replayRejected": True, "resumeCalls": 1}, "Live replay")
            guardian.shutdown()
        else:
            require(guardian.process.wait(timeout=10) == crash["CODES"][mode], "Crash injection code")

        sealed_before = (crash["hashes_at"](journal), crash["hashes_at"](authority))
        verdict = classifier(bridge, dict(policy=policy_raw, policySha256=policy_pin, expected=context,
                            stage=stage, receipt=receipt, journal=str(journal), authority=str(authority)))
        require(verdict == dict(state="RETURN_RECORDED" if confirmed else "OUTCOME_UNKNOWN_RETURN_UNATTESTED",
                                holdReservation=True, releaseAllowed=False, resumeAllowed=False),
                "Authenticated recovery")
        require(sealed_before == (crash["hashes_at"](journal), crash["hashes_at"](authority)),
                "Readback modified evidence")
        resumed = mode != "intent-before-call"
        if resumed:
            witness = previous["await_witness"](scratch / "witness.json")
            require((witness["pid"], witness["birth"], witness["lock"]) ==
                    (pin["pid"], pin["birth"], list(identity)), "Inherited witness lock")
        parent.shutdown()
        require(api.alive(child), "Test lost witness early")
        base["expect_busy"](api, lock)
        if resumed:
            (scratch / "finish").touch(exist_ok=False)
        else:
            require(not (scratch / "witness.json").exists(), "Unexpected execution")
            job.close()
        require(api.wait(child, 10000) == 0, "Witness exit")
        require((scratch / "witness.json").exists() == resumed, "Final witness marker")
        base["assert_free"](api, lock, identity)
        require(crash["hashes_at"](state) == before and not list(state.glob("*-released.json")), "Registry changed")
        return dict(case=mode, distinctSignerProcesses=True, signedStageBeforeResume=True,
                    signedReturnAfterActualSyscall=confirmed, independentlyObservedWitnessRan=resumed,
                    separateProcessReadback=verdict["state"], operationalAuthorization=False,
                    holdReservation=True, released=False, retainedRecordsUnchanged=3)
    finally:
        (scratch / "finish").touch(exist_ok=True)
        job.close()
        if parent is not None:
            parent.cleanup()
        if guardian is not None:
            guardian.cleanup()
        for signer in (stage_signer, return_signer):
            if signer is not None:
                signer.close()
        if child:
            try:
                require(api.wait(child, 10000) == 0, "Witness cleanup")
            finally:
                api.close_handle(child)


def main():
    require(os.environ.get("COMPUTERNAME", "").upper() == "DSG-SHARED", "Wrong host")
    root = Path(__file__).resolve().parent
    require(sha(NODE.read_bytes()) == NODE_PIN, "Node pin")
    bridge = exact(root / "bridge.cjs", BRIDGE_PIN).decode("ascii")
    crash = {"__name__": "pinned_recovery_fixture", "__file__": str(PREVIOUS)}
    exec(compile(exact(PREVIOUS, PREVIOUS_PIN), str(PREVIOUS), "exec"), crash)
    base, previous, suspended, last = crash["verified_bases"]()
    require(sha(base["CANDIDATE"].read_bytes()) == base["CANDIDATE_SHA"], "R18 candidate")
    api = base["load_api"]()
    records = []
    for mode in crash["CODES"]:
        with tempfile.TemporaryDirectory(prefix="DSG-custody-", dir=root) as folder:
            scratch = Path(folder).resolve()
            require(scratch.parent == root, "Scratch containment")
            records.append(exercise(crash, base, previous, suspended, last, api, bridge, scratch, mode))
    print(json.dumps(dict(schema="BKL046_R18_SIGNED_REAL_RESUME_FIXTURE_V1", cases=records,
                          ephemeralRoleKeys=True, separateServiceIdentities=False,
                          canonicalRegistryAccesses=0, nativeAdmissionRequested=False, pixInsightStarted=False,
                          powerLossTested=False, productionQualified=False),
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
