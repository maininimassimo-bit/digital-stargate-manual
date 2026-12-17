"""Use the installed guardian code and real process handles against a test registry."""

from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
from queue import Queue
import runpy
import subprocess
import sys
import tempfile
from threading import Thread


HERE = Path(__file__).resolve().parent
API = runpy.run_path(str(HERE / "lettore.py"))
NODE = Path("C:/Program Files/DSG-MARS-v12-Signer/node.exe")
PROOF = HERE / "contratto.cjs"


def reader():
    return API["load"](API["READER"], API["READER_SHA"])


def receive(child):
    queue = Queue(maxsize=1)
    Thread(target=lambda: queue.put(child.stdout.readline(8192)), daemon=True).start()
    raw = queue.get(timeout=8)
    assert raw.endswith(b"\n"), f"Test process exited with {child.poll()}"
    return json.loads(raw)


def send(child, row):
    child.stdin.write(json.dumps(row).encode("ascii") + b"\n")
    child.stdin.flush()


def launch(stack, role, state):
    child = subprocess.Popen([sys.executable, "-I", "-S", "-B", __file__, role, str(state)],
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)

    def finish():
        child.stdin.close()
        try:
            child.wait(timeout=3)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait(timeout=5)
        child.stdout.close()

    stack.callback(finish)
    return child


def reject(attempt, reason):
    try:
        attempt()
    except (ValueError, RuntimeError) as error:
        assert str(error) == reason, str(error)
    else:
        raise AssertionError(reason)


def identity(installed, pid):
    observers = installed["reads"].ProcessObservers(installed["r4"].toolhelp)
    with observers.open(pid) as handle:
        facts = observers.sample({pid: handle})[pid]
    return dict(pid=pid, session=installed["session_of"](pid),
                creationFiletime=str(facts["creationFiletime"]))


def verify_observer_contract(lease):
    for path, digest in (
        (NODE, "b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484"),
        (PROOF, "fe62ac13822089c8838f14f2653374b2379ebe0dda807c7d1fa921d28f5551e6"),
    ):
        assert sha256(path.read_bytes()).hexdigest() == digest
    environment = {key: value for key, value in os.environ.items() if not key.upper().startswith("NODE_")}
    subprocess.run([NODE, PROOF], input=json.dumps(lease).encode("ascii"), check=True, timeout=10,
                   env=environment, creationflags=subprocess.CREATE_NO_WINDOW)


def exercise(installed, state):
    with ExitStack() as stack:
        guardian = launch(stack, "guardian", state)
        ready = receive(guardian)
        assert ready["status"] == "LEASE_READY"
        parent = launch(stack, "parent", state)
        original = receive(parent)
        send(guardian, {"command": "BIND_ORIGINAL", "pid": parent.pid,
                        "creationFiletime": original["creationFiletime"]})
        ack = receive(guardian)
        assert ack["status"] == "ORIGINAL_BOUND"
        active, acquired, record = installed["reads"].read_records(state, guardian.pid)
        assert active[0] == acquired[0]
        scope = dict(operation=installed["OPERATION"], reservation=ready["reservation"], session=original["session"],
                     request="broker-lease-fixture", originalParentPid=parent.pid,
                     currentSha256=installed["PINS"][installed["ROOT"] / "CURRENT.json"],
                     r4ManifestSha256=installed["PINS"][installed["ROOT"] / "MANIFEST-R4.json"])
        grant = {key: scope[key] for key in ("operation", "reservation", "currentSha256", "r4ManifestSha256")}
        grant.update(milestone="BKL-046", guardianPid=guardian.pid, activeSha256=installed["digest"](active[0]),
                     originalSha256=installed["digest"](record[0]))
        fd3 = dict(scope={**scope, "originalParentFiletime": original["creationFiletime"]},
                   ack=ack, grant=grant, guardian_pid=guardian.pid)
        own = identity(installed, os.getpid())
        observe = lambda **binding: installed["_observe_existing"](state, **binding)

        def bind(facts=fd3, filetime=own["creationFiletime"]):
            return API["bind_lease"](observe, scope=scope, fd3=facts, caller_pid=own["pid"],
                                     caller_filetime=filetime)

        def enter(manager):
            with manager:
                pass

        reject(lambda: enter(bind({**fd3, "scope": {**fd3["scope"], "request": "another-request"}})),
               "DECAM_BROKER_FD3_SCOPE")
        reject(lambda: enter(bind(filetime="1")), "DECAM_R4_CALLER_FILETIME")
        with bind() as read:
            snapshot = read()
            assert snapshot["reservation"] == scope["reservation"] and read() == snapshot
            assert snapshot["originalParentFiletime"] == original["creationFiletime"]
            verify_observer_contract(snapshot)
            assert read() == snapshot
            assert parent.poll() is None
        reject(read, "DECAM_BROKER_FD3_FENCED")
        original_file = state / f"{scope['reservation']}-original.json"
        with bind() as read:
            original_file.write_bytes(record[0] + b"\n")
            try:
                reject(read, "DECAM_R4_RECORD_PIN")
            finally:
                original_file.write_bytes(record[0])
            reject(read, "DECAM_BROKER_FD3_FENCED")
        with bind() as read:
            assert read() == snapshot
            parent.stdin.close()
            assert parent.wait(timeout=5) == 37
            reject(read, "ORIGINAL_PROCESS_NOT_LIVE")
            reject(read, "DECAM_BROKER_FD3_FENCED")
        assert not (state / f"{scope['reservation']}-released.json").exists()


def main():
    installed = reader()
    if len(sys.argv) > 1:
        role, location = sys.argv[1:]
        state = Path(location)
        assert state.name == "replica" and state.parent.name.startswith("dsg-decam-broker-lease-")
        assert state.parent.parent.resolve() == Path(tempfile.gettempdir()).resolve()
        if role == "guardian":
            raise SystemExit(installed["r4"].serve("BKL-046", installed["OPERATION"], state=state,
                                                   scanner=lambda: []))
        assert role == "parent"
        print(json.dumps(identity(installed, os.getpid())), flush=True)
        sys.stdin.buffer.read(1)
        raise SystemExit(37)
    with tempfile.TemporaryDirectory(prefix="dsg-decam-broker-lease-") as work:
        exercise(installed, Path(work) / "replica")

    def invoke(lookups):
        return API["serve_with_canonical_lease"](
            configuration={}, lookups=lookups, fd3={}, caller_pid=0, caller_filetime="",
            image_path_sha256="b" * 64, bridge={}, operator_sid="", scope={},
            enrollment_nonce="", expires_ms=0, ready=None, confirmed=None,
        )

    reject(lambda: invoke({"lease": lambda: {}}), "DECAM_BROKER_CALLER_LEASE_NOT_ALLOWED")
    verbs = ("claim", "startMaterial", "window", "windowChallenge", "consume")
    reject(lambda: invoke(dict.fromkeys(verbs, lambda *args: None)), "DECAM_OPERATOR_TOKEN_SCOPE")
    print(json.dumps({
        "installedCoordinatorInReplica": True, "matchingLiveReadback": True,
        "anotherRequestAndWrongFiletimeRejected": True, "parentExitRejectedAndFenced": True,
        "changedRecordRejectedEvenAfterRestoration": True,
        "callerLeaseOverrideRejected": True, "ordinaryTokenDenied": True,
        "actualObserverVerifierAcceptedLiveParentFiletime": True,
        "previousProjectionAndFiletimeDriftRejected": True,
        "observerSigningFixtureOnly": True,
        "canonicalAdmissionRequested": False, "pixInsightStarted": False,
    }, indent=2))


if __name__ == "__main__":
    main()
