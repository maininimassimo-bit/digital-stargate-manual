"""Run one normal Qt/SCM orientation attempt against a prepared, isolated R4 replica."""
from contextlib import contextmanager
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
import os
import re
from pathlib import Path
import subprocess
import sys
from time import monotonic, sleep
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).parent))

from ammissione import LiveAdmission
from applicazione import ApplicationSupervisor, observe_spawn
from assembla import assemble
from chiudi_sonda import EXIT, close_orientation
from conferma import wire
from consegna_fixture import NONCE, load_held, replica_root, write_once
from controller_fixture import assemble_request, connect_fixture
from evidenze_sonda import OrientationEvidence
from finestra_nativa import describe
from fonte_r4 import ProcessWitness, ReadAuthority, identity, kernel
from osservatore_fixture_scm import run_observer
from permessi_sonda import ProbeAuthority
from ricevuta_orientamento import RESULT, endpoint_for
from rilascio import OrientationRelease, read_reply
from verifica import OPERATION, verify_observations
from collaudo_firma_live import node
from vault_dpapi import NODE

HERE = Path(__file__).parent
QT_RUNTIME = "C:/Program Files/DSG-MARS-UI-v11/qt-runtime"
R4 = "d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def send(stream, value):
    frame = wire(value) + b"\n"
    require(len(frame) <= 32768, "ZTF_QT_RUN_REPLICA_FRAME_SIZE")
    stream.write(frame)
    stream.flush()


def source(witness):
    return dict(pid=witness.pid, creation=witness.creation, session=witness.session)


def local_scope(nonce, directory):
    require(type(nonce) is str and NONCE.fullmatch(nonce) and directory == replica_root(nonce) and
            os.environ.get("COMPUTERNAME", "").upper() == "DSG-SHARED", "ZTF_QT_RUN_SCOPE")
    return directory


def authority(data, original, guardian):
    return ReadAuthority(Path(data["state"]), directory_id=tuple(data["directoryId"]),
        reservation=data["admitted"]["reservation"], original=original, guardian=guardian,
        caller_pid=data["controller"], record_pins=data["pins"], operation=OPERATION)


def wait_json(path, expected_id, seconds):
    end = monotonic() + seconds
    while monotonic() < end:
        try:
            return json.loads(load_held(path, expected_id))
        except FileNotFoundError:
            sleep(.05)
    raise TimeoutError("ZTF_QT_RUN_MAILBOX_TIMEOUT")


@contextmanager
def process_dacl_handle(witness):
    witness.check()
    handle = kernel.OpenProcess(0x161000, False, witness.pid)
    if not handle:
        raise ct.WinError(ct.get_last_error())
    try:
        witness.check()
        yield handle
    finally:
        kernel.CloseHandle(handle)


def read_fixture(nonce, root, filename):
    local_scope(nonce, root)
    return json.loads(load_held(root / filename, identity(root, directory=True)))


def observed_window(witness):
    query = kernel.QueryFullProcessImageNameW
    query.argtypes = (w.HANDLE, w.DWORD, w.LPWSTR, ct.POINTER(w.DWORD))
    query.restype = w.BOOL
    name = ct.create_unicode_buffer(32768)
    length = w.DWORD(len(name))
    return bool(query(witness.handle, 0, name, ct.byref(length))) and Path(name.value) == Path(sys.executable)


def observer_main():
    data = read_reply(sys.stdin.buffer, 15, maximum=32768)
    root = local_scope(data["nonce"], Path(data["root"]))
    original, guardian = (ProcessWitness(**data[key]) for key in ("original", "guardian"))
    try:
        live = authority(data, original, guardian)
        with OrientationEvidence(work=data["work"], admitted=data["admitted"], claim=data["claim"],
                read_live=live.read, verify_image=observed_window, script_sha256=data["script"], max_arcsec=.05,
                title=data["title"], window_class=None) as evidence:
            result = run_observer(data["nonce"], work=root, logon_sid=data["logonSid"], authority=live,
                admitted=data["admitted"], claim=data["claim"], evidence=evidence,
                start_request=data["startRequest"], report_ready=lambda row: send(sys.stdout.buffer, row),
                read_peer=lambda: read_reply(sys.stdin.buffer, 60, maximum=2048))
        send(sys.stdout.buffer, result)
    finally:
        original.close()
        guardian.close()


def parent_main():
    data = read_reply(sys.stdin.buffer, 30, maximum=32768)
    nonce = data["nonce"]
    root = local_scope(nonce, Path(data["root"]))
    original, guardian = (ProcessWitness(**data[key]) for key in ("original", "guardian"))
    live = authority(data, original, guardian)
    admitted, claim = data["admitted"], data["claim"]
    work = Path(data["work"])
    require(work == root / admitted["reservation"] and original.pid == os.getpid() and live.read() == admitted,
            "ZTF_QT_RUN_PARENT")
    title = "BKL046 orientation " + admitted["reservation"][:8]
    witness_script = work / "qt-witness.py"
    source_text = (HERE / "testimone-qt.py").read_text(encoding="utf-8")
    require(source_text.count("QTimer.singleShot(7000") == 1, "ZTF_QT_RUN_WITNESS_SOURCE")
    with witness_script.open("x", encoding="utf-8") as file:
        file.write(source_text.replace("QTimer.singleShot(7000", "QTimer.singleShot(90000"))
    app = subprocess.Popen([sys.executable, "-I", "-S", "-B", str(witness_script),
        QT_RUNTIME, str(work / "qt-fixture.png"), title, "ordinary"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    witness = observe_spawn(app)
    observer = peer = None
    try:
        shown = read_reply(app.stdout, 20)
        supervisor = ApplicationSupervisor.__new__(ApplicationSupervisor)
        supervisor.process, supervisor._witness = app, witness
        facts = supervisor.observe()
        require(bool(describe(shown["hwnd"], facts["pid"])), "ZTF_QT_RUN_WINDOW")
        observed = dict(data["fixture"], scope=data["scope"], pid=facts["pid"])
        selected = verify_observations(observed, expected_scope=data["scope"], expected_pid=facts["pid"], max_arcsec=.05)
        (work / RESULT).write_bytes(wire(dict(schema="BKL046_ZTF_ORIENTATION_OBSERVATION_RECEIPT_V1",
            admission=admitted, pid=facts["pid"], creationFiletime=facts["creationFiletime"],
            scriptSha256=data["script"], rawObservations=observed, selected=selected)))
        start = dict(admitted, action="START_ORIENTATION_PROBE", scriptSha256=data["script"], argvSha256="b"*64,
                     profileSlot=221, claimSha256=claim["claimSha256"])
        observer = subprocess.Popen([sys.executable, "-I", "-S", "-B", str(Path(__file__)), "observer"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        peer = observe_spawn(observer)
        send(observer.stdin, dict(data, title=title, startRequest=start))
        public = read_reply(observer.stdout, 20)
        request = assemble_request(nonce, authority=live, guardian=guardian, observer=peer, admitted=admitted,
            claim=claim, configuration=data["configuration"], record_pins=data["pins"], directory_id=data["directoryId"],
            controller_pid=data["controller"], public=public, blob_pin=data["blobSha256"], logon_sid=data["logonSid"])

        def dispatch(current_nonce, request_pin):
            pending = root / "pending"
            write_once(pending / "dispatch.json", identity(pending, directory=True),
                       wire(dict(nonce=current_nonce, requestSha256=request_pin)))
            output = root / "control-out"
            row = wait_json(output / "dispatch-return.json", data["controlOutId"], 45)
            require(row["nonce"] == nonce and row["requestSha256"] == request_pin and row["nativeStart"] == 0,
                    "ZTF_QT_RUN_DISPATCH_RETURN")
            return row["imageSha256"]

        def bind_observer(row):
            send(observer.stdin, row)
            return True

        close_request = exit_proof = None
        with process_dacl_handle(guardian) as guardian_handle, process_dacl_handle(peer) as observer_handle:
            with connect_fixture(nonce, "signed", request=request, authority=live, admitted=admitted,
                    pending_identity=data["pendingId"], output_identity=data["serviceOutId"],
                    guardian_handle=guardian_handle, observer_handle=observer_handle,
                    dispatch=dispatch, bind_observer_peer=bind_observer) as (channel, identity_receipt):
                with node(HERE / "ponte-sonda.cjs") as bridge:
                    verifier = ProbeAuthority(bridge, data["configuration"], read_live=live.read,
                        read_prepared=lambda: start, read_close=lambda: close_request, read_exit=lambda: exit_proof,
                        fetch_packet=channel, fetch_release_packet=channel.release)
                    require(verifier.join(claim) and verifier.consume_start(verifier.authorize_start(start), start),
                            "ZTF_QT_RUN_START_PERMIT")

                    def close(request):
                        nonlocal close_request
                        close_request = dict(request)
                        return verifier.authorize_close(request)

                    def release(proof):
                        nonlocal exit_proof
                        exit_proof = dict(proof)
                        return verifier.authorize_release(proof)

                    result = close_orientation(work=work, admitted=admitted, claim=claim, application=supervisor,
                        read_live=live.read, script_sha256=data["script"], max_arcsec=.05, title=title,
                        window_class=None, authorize_close=close, consume_close=verifier.consume_close,
                        authorize_release=release, read_release_permit=verifier.read_release_permit, seconds=12)
                    require(verifier.shutdown(), "ZTF_QT_RUN_BRIDGE_EXIT")
        require(app.poll() == 0, "ZTF_QT_RUN_WITNESS_EXIT")
        observer_result = read_reply(observer.stdout, 12)
        require(observer_result["signedEvidence"] == 3 and observer_result["reservation"] == admitted["reservation"],
                "ZTF_QT_RUN_OBSERVER_EVIDENCE")
        output = root / "service-out"
        terminal = wait_json(output / "terminal.json", data["serviceOutId"], 20)
        require(terminal["outcome"] == "SIGNED" and terminal["result"]["vaultReads"] == 3 and
                terminal["result"]["restricted"] is True and terminal["result"]["session"] == 0 and
                terminal["result"]["reservation"] == admitted["reservation"] and
                terminal["result"]["pid"] == identity_receipt["issuer"]["pid"] and
                terminal["requestSha256"] == identity_receipt["requestSha256"], "ZTF_QT_RUN_TERMINAL_EVIDENCE")
        send(sys.stdout.buffer, dict(result, fixtureIssuer=identity_receipt, terminal=terminal))
    finally:
        for process in (observer, app):
            if process is not None:
                if process.stdin and not process.stdin.closed:
                    process.stdin.close()
                if process.poll() is None:
                    process.terminate()
                process.wait(timeout=10)
        if peer:
            peer.close()
        witness.close()
        original.close()
        guardian.close()


def parent_failure(returncode, stderr):
    codes = {
        b"ZTF_QT_RUN_PARENT", b"ZTF_QT_RUN_WITNESS_SOURCE", b"ZTF_QT_RUN_WINDOW",
        b"ZTF_RELEASE_GUARDIAN_REPLY", b"ZTF_RELEASE_REPLY_LIMIT",
        b"ZTF_QT_RUN_START_PERMIT", b"ZTF_QT_RUN_WITNESS_EXIT",
        b"ZTF_QT_RUN_FRAME_SIZE", b"ZTF_QT_RUN_REPLICA_FRAME_SIZE",
    }
    header = b"Traceback (most recent call last):"
    lines = stderr.rstrip().splitlines()
    start = next((i for i in range(len(lines) - 1, -1, -1) if lines[i] == header), None)
    component, line, code = "unknown", "0", "UNKNOWN"
    if start is not None and start + 1 < len(lines):
        final = re.fullmatch(rb"ValueError: (ZTF_[A-Z0-9_]+)", lines[-1])
        if final and final[1] in codes:
            code = final[1].decode("ascii")
        elif re.fullmatch(rb"(?:PermissionError|OSError): \[WinError 5\].*", lines[-1]):
            code = "WINERROR_5"
        elif lines[-1] == b"KeyError: 'PATH'":
            code = "MISSING_PATH"
        if code != "UNKNOWN":
            pattern = (rb'  File "[^"\r\n]*[\\/](collauda-combinata\.py|controller_fixture\.py|'
                       rb'osservatore_fixture_scm\.py|rilascio\.py|finestra_nativa\.py|testimone-qt\.py)",'
                       rb' line ([1-9][0-9]{0,5}), in .+')
            frames = [re.fullmatch(pattern, item) for item in lines[start + 1:-1]]
            found = next((item for item in reversed(frames) if item), None)
            if found:
                component, line = (part.decode("ascii") for part in found.groups())
    return f"ZTF_QT_RUN_PARENT_RESULT exit={returncode} stderrBytes={len(stderr)} component={component}:{line} code={code}"


def attempt(nonce, root, fixture, plan):
    local_scope(nonce, root)
    require(fixture.is_file() and fixture.parent == root and plan["nonce"] == nonce, "ZTF_QT_RUN_FIXTURE_INPUT")
    state = root / "state"
    require(state.is_dir() and not list(state.iterdir()), "ZTF_QT_RUN_FRESH_STATE")
    guardian_path = HERE / "guardiano-qt-replica.py"
    guard = subprocess.Popen([sys.executable,"-I","-S","-B",str(guardian_path),str(state),"ordinary",
        str(HERE / "coordinator-fixture.py")], stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    guardian = observe_spawn(guard)
    scientific = original = None
    try:
        ready = read_reply(guard.stdout, 15)
        require(ready["status"] == "LEASE_READY", "ZTF_QT_RUN_R4_READY")
        reservation = ready["reservation"]
        work = root / reservation
        work.mkdir()
        scientific = subprocess.Popen([sys.executable,"-I","-S","-B",str(Path(__file__)),"parent"],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        original = observe_spawn(scientific)
        send(guard.stdin, dict(command="BIND_ORIGINAL", pid=original.pid, creationFiletime=str(original.creation)))
        require(read_reply(guard.stdout, 15)["status"] == "ORIGINAL_BOUND", "ZTF_QT_RUN_R4_BOUND")
        names = ("active.json",f"{reservation}-acquired.json",f"{reservation}-original.json")
        pins = {name:sha256((state/name).read_bytes()).hexdigest() for name in names}
        directory_id = identity(state,directory=True)
        binding = ReadAuthority(state, directory_id=directory_id, reservation=reservation, original=original,
                                guardian=guardian, caller_pid=os.getpid(), record_pins=pins, operation=OPERATION)
        admitted = binding.read()
        scope = dict(operation=OPERATION, reservation=reservation, session=original.session, request="testimone",
                     subjectSha256=plan["configuration"]["subjectSha256"])
        handoff_nonce = uuid4().hex
        live = LiveAdmission(scope=scope, admission=admitted, nonce=handoff_nonce,
            endpoints=[endpoint_for(handoff_nonce)], seconds=15, operation=OPERATION)
        _, script = assemble(scope=scope, nonce=handoff_nonce, live_pin=live.launch_pin(),
            native_profile=dict(reservation=reservation, slot=221, configDirectory="C:/fixture"))
        with node(HERE / "ponte-sonda.cjs") as bridge:
            verifier = ProbeAuthority(bridge, plan["configuration"], read_live=binding.read,
                                      read_prepared=None, read_close=None, read_exit=None, fetch_packet=None)
            claim = verifier.acquire()
            require(verifier.bind() and verifier.shutdown(), "ZTF_QT_RUN_REPLICA_CLAIM")
        release = OrientationRelease(state=state, authority=binding, guardian=guard, parent=scientific, witness=original,
                                     claim_sha256=claim["claimSha256"], require_permit=True)
        send(scientific.stdin, dict(plan, root=str(root), state=str(state), work=str(work), admitted=admitted, scope=scope,
            claim=claim, original=source(original), guardian=source(guardian), controller=os.getpid(), pins=pins,
            directoryId=list(directory_id), fixture=json.loads(fixture.read_bytes()), script=script))
        scientific.stdin.close()
        scientific.stdin = None
        stdout, stderr = scientific.communicate(timeout=150)
        if scientific.returncode != 0 or stderr:
            raise ValueError(parent_failure(scientific.returncode, stderr))
        result = json.loads(stdout)
        require(result["originalExitVerified"] is True, "ZTF_QT_RUN_EXIT_EVIDENCE")
        released = release.commit(work / EXIT, result["evidenceSha256"])
        require(released["activeAbsent"] and released["originalRecordsVerified"], "ZTF_QT_RUN_RELEASE")
        return dict(nonce=nonce, reservation=reservation, retainedFixtureRelease=True, issuer=result["fixtureIssuer"],
                    terminal=result["terminal"], nativeAdmission=False, pixInsightStarted=False)
    finally:
        if scientific and scientific.poll() is None:
            scientific.terminate()
            scientific.wait(timeout=10)
        if guard.stdin and not guard.stdin.closed:
            guard.stdin.close()
        guard.wait(timeout=15)
        guardian.close()
        if original:
            original.close()


if __name__ == "__main__":
    if sys.argv[1:] == ["parent"]:
        parent_main()
    elif sys.argv[1:] == ["observer"]:
        observer_main()
    else:
        nonce = sys.argv[1]
        root = local_scope(nonce, Path(sys.argv[2]))
        control = root / "control-out"
        launch = wait_json(control / "qt-start-gate.json", identity(control, directory=True), 120)
        require(launch == {"nonce":nonce,"pid":os.getpid(),"schema":"ZTF_QT_FIXTURE_JOB_GATE_V1"},
                "ZTF_QT_RUN_JOB_GATE")
        plan = read_fixture(nonce, root, "controller.json")
        send(sys.stdout.buffer, attempt(nonce, root, root/"fixture.json", plan))
