"""Use the installed guardian implementation in an isolated registry on DSG-Shared."""

import json
import os
from pathlib import Path
from queue import Queue
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from osserva import OPERATION, PINS, PLAN_SHA, ROOT, _observe_existing, absent, digest, r4, reads, session_of


def send(process, body):
    process.stdin.write(json.dumps(body).encode("ascii") + b"\n")
    process.stdin.flush()


def refused(callback, reason):
    try:
        callback()
    except ValueError as exc:
        assert str(exc) == reason, exc
    else:
        raise AssertionError(f"Expected refusal: {reason}")


def parent():
    binding = json.loads(sys.stdin.buffer.readline())
    state = Path(binding.pop("state"))
    assert state.drive == "O:" and state.name == "isolato" and state.parent.name.startswith("decam-r4-lab-")
    with _observe_existing(state, **binding) as observe:
        evidence = observe()
        assert evidence["renderer"]["parentPid"] == evidence["node"]["originalParentPid"] == os.getpid()
        assert evidence["renderer"]["callerPid"] == os.getppid()
        assert evidence["renderer"]["parentFiletime"] == binding["scope"]["originalParentFiletime"]
        assert evidence["renderer"]["descriptorSha256"] == PLAN_SHA
        assert all(evidence["renderer"][key] == evidence["node"][key]
                   for key in ("operation", "reservation", "session", "currentSha256", "activeSha256", "originalSha256"))
        row = dict(binding["scope"], originalParentFiletime=str(int(binding["scope"]["originalParentFiletime"]) + 1))
        refused(lambda: _enter(state, binding | dict(scope=row)), "DECAM_R4_ORIGINAL_ACK")
        changed = dict(binding["grant"], originalSha256="0"*64)
        refused(lambda: _enter(state, binding | dict(grant=changed)), "DECAM_R4_RECORD_PIN")
        row = dict(binding["scope"], session=binding["scope"]["session"]+1)
        refused(lambda: _enter(state, binding | dict(scope=row)), "DECAM_R4_PROCESS_RELATION")
        marker = state / (binding["scope"]["reservation"] + "-released.json")
        with marker.open("xb") as candidate:
            candidate.write(b"{}")
        try:
            refused(observe, "DECAM_R4_ALREADY_RELEASED")
        finally:
            marker.unlink()
    print(json.dumps(dict(parentPid=os.getpid(), observed=evidence, changedFiletimeRefused=True,
                          changedOriginalDigestRefused=True, releaseMarkerRefused=True,
                          changedSessionRefused=True)), flush=True)


def _enter(state, binding):
    with _observe_existing(state, **binding):
        pass


def run():
    canonical = ROOT / "state" / "active.json"
    assert absent(canonical)
    with TemporaryDirectory(prefix="decam-r4-lab-", dir="O:/") as folder:
        state = Path(folder) / "isolato"
        args = [sys.executable, "-I", "-B", "-S", str(Path(__file__))]
        children = []
        try:
            guardian = subprocess.Popen([*args, "guardian", str(state)],
                                        stdin=subprocess.PIPE, stdout=subprocess.PIPE)
            children.append(guardian)
            responses = Queue()

            def read_guardian():
                for line in guardian.stdout:
                    responses.put(json.loads(line))
                responses.put(None)

            Thread(target=read_guardian, daemon=True).start()
            ready = responses.get(timeout=12)
            assert ready["status"] == "LEASE_READY"
            reservation = ready["reservation"]
            original = subprocess.Popen([*args, "parent"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
            children.append(original)
            inspectors = reads.ProcessObservers(r4.toolhelp)
            with inspectors.open(original.pid) as handle:
                filetime = str(inspectors.sample({original.pid: handle})[original.pid]["creationFiletime"])
            send(guardian, dict(command="BIND_ORIGINAL", pid=original.pid, creationFiletime=filetime))
            ack = responses.get(timeout=12)
            assert ack == dict(status="ORIGINAL_BOUND", pid=original.pid, creationFiletime=filetime, callerPid=os.getpid())
            acquired = (state / f"{reservation}-acquired.json").read_bytes()
            original_raw = (state / f"{reservation}-original.json").read_bytes()
            scope = dict(operation=OPERATION, reservation=reservation, originalParentPid=original.pid,
                         session=session_of(original.pid), originalParentFiletime=filetime)
            grant = dict(operation=OPERATION, reservation=reservation, milestone="BKL-046", guardianPid=guardian.pid,
                         currentSha256=PINS[ROOT / "CURRENT.json"], r4ManifestSha256=PINS[ROOT / "MANIFEST-R4.json"],
                         activeSha256=digest(acquired), originalSha256=digest(original_raw))
            send(original, dict(scope=scope, ack=ack, grant=grant, guardian_pid=guardian.pid, state=str(state)))
            response, _ = original.communicate(timeout=18)
            assert original.returncode == 0
            result = json.loads(response)
            assert result["parentPid"] == original.pid
            send(guardian, dict(command="RELEASE"))
            assert responses.get(timeout=12) == {"status": "LEASE_RELEASED"}
            assert guardian.wait(timeout=8) == 0 and absent(state / "active.json")
            assert (state / f"{reservation}-acquired.json").read_bytes() == acquired
            assert (state / f"{reservation}-original.json").read_bytes() == original_raw
            released = json.loads((state / f"{reservation}-released.json").read_bytes())
            assert released["parentExitCode"] == 0 and released["reservation"] == reservation
            assert absent(canonical)
            result.update(replicaReleased=True, canonicalAdmissionRequested=False, pixInsightStarted=False)
            return result
        finally:
            for child in reversed(children):
                if child.poll() is None:
                    child.kill()
                    child.wait(timeout=5)


if __name__ == "__main__":
    if sys.argv[1] == "guardian":
        state = Path(sys.argv[2])
        assert state.drive == "O:" and state.name == "isolato" and not state.exists()
        assert state.parent.parent == Path("O:/") and state.parent.name.startswith("decam-r4-lab-")
        raise SystemExit(r4.serve("BKL-046", OPERATION, state=state))
    if sys.argv[1] == "parent":
        parent()
    else:
        report = run()
        with Path(sys.argv[1]).open("x", encoding="ascii") as output:
            json.dump(report, output, indent=2)
            output.write("\n")
