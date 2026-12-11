"""Rehearse the three-arm close on one original Qt top-level window."""

import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic, sleep
from uuid import uuid4


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(HERE), *(str(ROOT / name) for name in (
    "BKL046-MARS-DECam-Pubblicazione-Differenziale-20261209",
    "BKL046-MARS-DECam-Trasporto-Differenziale-20261209",
))]
from chiusura import DifferentialClose, millis
from finestra import wait_window_gone, window_call
from terminale import DifferentialTerminal, OPERATION, digest
from trasporto import ARMS, canonical

GUI = """
import json
import os
from pathlib import Path
import sys
sys.path.insert(0,sys.argv[1])
from PySide6.QtCore import QTimer,Qt
from PySide6.QtWidgets import QApplication,QPlainTextEdit
app=QApplication([])
window=QPlainTextEdit('DECam Orion differential close witness')
window.setWindowTitle('DSG DECam testimone differenziale')
window.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
window.resize(430,210)
window.show()
root=Path(sys.argv[2])
with (root/'window.tmp').open('x') as out:
    json.dump(dict(pid=os.getpid(),hwnd=int(window.winId())),out)
(root/'window.tmp').rename(root/'window.json')
QTimer.singleShot(28000,lambda:app.exit(41))
raise SystemExit(app.exec())
"""

NODE = Path("C:/Program Files/DSG-MARS-v12-Signer/node.exe")


def refuse(action, reason):
    try:
        action()
    except ValueError as exc:
        assert str(exc) == reason, exc
    else:
        raise AssertionError(f"Expected refusal: {reason}")


def facts(process, handle, image_sha):
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)]*4
    kernel.GetProcessTimes.restype = wintypes.BOOL
    kernel.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    kernel.GetExitCodeProcess.restype = wintypes.BOOL
    times = [wintypes.FILETIME() for _ in range(4)]
    code = wintypes.DWORD()
    assert kernel.GetProcessTimes(handle, *(ctypes.byref(stamp) for stamp in times))
    assert kernel.GetExitCodeProcess(handle, ctypes.byref(code))
    birth, end = [str(stamp.dwHighDateTime << 32 | stamp.dwLowDateTime) for stamp in times[:2]]
    polled = process.poll()
    return dict(state="ORIGINAL_HANDLE_RUNNING" if polled is None else "ORIGINAL_HANDLE_EXIT_OBSERVED",
                sameOriginalPopenAndHandle=int(process._handle)==handle,pid=process.pid,creationFiletime=birth,
                imageSha256=image_sha,originalHandleExitFiletime=end,originalHandleExitCode=code.value,
                popenExitAfter=polled)


def session_of(pid):
    query = ctypes.WinDLL("kernel32", use_last_error=True).ProcessIdToSessionId
    query.argtypes = [wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
    query.restype = wintypes.BOOL
    session = wintypes.DWORD()
    assert query(pid, ctypes.byref(session)) and session.value > 0
    return session.value


def run(case, root, open_locks):
    reservation = str(uuid4())
    directory = root / reservation
    directory.mkdir()
    registry = directory / "fixture-registry"
    registry.mkdir()
    image = digest(Path(sys.executable).read_bytes())
    own_pid = os.getpid()
    kernel = ctypes.WinDLL("kernel32")
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    own_handle = kernel.GetCurrentProcess()
    kernel.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)]*4
    times = [wintypes.FILETIME() for _ in range(4)]
    assert kernel.GetProcessTimes(own_handle, *(ctypes.byref(stamp) for stamp in times))
    parent_filetime = str(times[0].dwHighDateTime << 32 | times[0].dwLowDateTime)
    scope = dict(operation=OPERATION, reservation=reservation, session=session_of(own_pid), request="close-fixture",
                 nonce=uuid4().hex, descriptorSha256="4"*64)
    binding = "8"*64
    invocations = {arm:"close-"+arm for arm in ARMS}
    acquired = canonical(dict(protocol="DSG_PI_SERIAL_V1", operation=OPERATION, reservation=reservation,
                              milestone="BKL-046", coordinatorPid=222, startedUTC="fixture"))
    original = canonical(dict(pid=own_pid, creationFiletime=int(parent_filetime), callerPid=os.getppid()))
    for leaf,raw in (("active.json",acquired),(reservation+"-acquired.json",acquired),
                     (reservation+"-original.json",original)):
        (registry/leaf).write_bytes(raw)
    rows, requests = [], {}
    for n, arm in enumerate(ARMS, 1):
        stage_scope = {key:scope[key] for key in ("operation","reservation","session","request")}
        slot = dict(stage_scope, field="Orion", arm=arm, invocation=invocations[arm])
        request = canonical(dict(scope=slot, schema="BKL046_DECAM_DIFFERENTIAL_REQUEST_V1",
                                 nonce=scope["nonce"], descriptorSha256=scope["descriptorSha256"], sequence=n))
        requests[arm] = digest(request)
        reply = canonical(dict(scope=slot, sequence=n, requestSha256=requests[arm],
                               nonce=scope["nonce"], descriptorSha256=scope["descriptorSha256"],
                               evidence={"nativeOutcome":"MODEL_READ_BACK"}))
        (directory/f"stage-{n}-request.json").write_bytes(request)
        (directory/f"stage-{n}-reply.json").write_bytes(reply)
        rows.append(dict(arm=arm, sequence=n, replySha256=digest(reply), frameSha256=digest(b"fixture"+reply),
                         artifactsVerified=True,modelReviewed=True))
    if case == "incomplete":
        terminal = DifferentialTerminal(directory, scope, invocations, binding,
                                        assert_live=lambda:True, assert_artifacts=lambda:True, open_locks=open_locks)
        refuse(lambda: terminal.seal(rows[:2], requests), "DECAM_TERMINAL_STAGE_ORDER")
        return dict(case=case, witnessLaunched=False)
    proc = subprocess.Popen([sys.executable,"-I","-S","-B","-c",GUI,
                             "C:/Program Files/DSG-MARS-UI-v11/qt-runtime",str(directory)],
                             stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
    handle = int(proc._handle)
    terminal = DifferentialTerminal(directory, scope, invocations, binding,
                                    assert_live=lambda:proc.poll() is None,
                                    assert_artifacts=lambda:True,open_locks=open_locks)
    close_attempts = []
    sealed = False
    closer = None
    try:
        deadline = monotonic()+6
        while not (directory/"window.json").is_file() and proc.poll() is None and monotonic()<deadline:
            sleep(.025)
        window = json.loads((directory/"window.json").read_bytes())
        assert window["pid"] == proc.pid
        child = facts(proc,handle,image)
        assert session_of(proc.pid) == scope["session"]
        report = terminal.seal(rows, requests)
        sealed = True
        refuse(lambda:terminal.release(lambda:proc.poll() is not None),"DECAM_TERMINAL_EXIT_UNPROVEN")
        target = dict(operation=OPERATION,reservation=reservation,request=scope["nonce"],
                      scientificRequest=scope["request"],descriptorSha256=scope["descriptorSha256"],
                      claimSha256=binding,pid=proc.pid,hwnd=window["hwnd"],session=scope["session"],
                      title="DSG DECam testimone differenziale",creationFiletime=child["creationFiletime"],
                      imageSha256=image,registry=str(registry),acquiredSha256=digest(acquired),
                      originalSha256=digest(original),callerPid=os.getppid(),
                      parentPid=own_pid,parentCreationFiletime=parent_filetime)
        def guarded_window(ticket, frame, *, close):
            if close:
                close_attempts.append(frame.name)
            return window_call(ticket,frame,close=close)
        closer = DifferentialClose(window_call=guarded_window,wait_window_gone=wait_window_gone,open_locks=open_locks)
        def wait_exit():
            proc.wait(timeout=8)
            return facts(proc,handle,image)
        def authorize(request):
            assert request["terminalSha256"] == report["receiptSha256"]
            original_scope = dict(scope, originalParentPid=own_pid)
            start = dict(reservation=reservation, session=scope["session"], originalParentPid=own_pid,
                         bindingSha256=binding, startPermitConsumed=True)
            data = dict(root=str(root), scope=original_scope, start=start, registry=str(registry),
                        current=digest(acquired), original=digest(original), image=image, python=sys.executable)
            peer = json.loads(subprocess.check_output([str(NODE),str(HERE/"osserva-prova.cjs")],
                                                       input=canonical(data),timeout=10))
            assert all(peer[key] == value for key,value in request.items())
            return dict(request, expiresMs=millis()+(-1 if case=="expired" else 14000))
        params = dict(terminal=terminal,directory=directory,target=target,
                      observe_original=lambda:facts(proc,handle,image),authorize=authorize,
                      consume=lambda permit,action:all(permit[key]==value for key,value in action.items()),
                      check_custody=lambda:proc.poll() is None,wait_original_exit=wait_exit,
                      verify_after_exit=lambda:proc.poll()==0)
        if case == "expired":
            refuse(lambda:closer.run(**params),"DECAM_CLOSE_PERMIT")
            assert not close_attempts and proc.poll() is None
            return dict(case=case,closePosted=False,expiredPermitRefused=True)
        proof = closer.run(**params)
        refuse(lambda:closer.run(**params),"DECAM_CLOSE_ALREADY_ATTEMPTED")
        assert proof["exitCode"]==0 and proof["windowGone"] and len(close_attempts)==1
        terminal.release(lambda:proc.poll()==0)
        sealed = False
        return dict(case=case,stageReceipts=len(report["observed"]["stages"]),closePosted=True,
                    actualExitCode=proof["exitCode"],windowGone=proof["windowGone"],
                    independentNodeReadback=True,frameSha256=proof["frameSha256"])
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=6)
        if closer is not None and closer._locks is not None:
            closer.release_after_exit(lambda:proc.poll() is not None)
        if sealed:
            terminal.release(lambda:proc.poll() is not None)
        proc.stderr.close()


if __name__ == "__main__":
    assert digest(NODE.read_bytes())=="b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484"
    package=Path(sys.argv[2])
    source=package/"tools/scientific_transients/native_read_locks.py"
    assert digest(source.read_bytes())=="e87c2880ef4f089da9da8709c23080fc7a495746be3f429840193c6dfc393bca"
    sys.path.insert(0,str(package))
    from tools.scientific_transients.native_read_locks import NativeReadLocks
    with TemporaryDirectory(prefix="decam-close-witness-",dir="O:/") as folder:
        cases=[run(case,Path(folder),NativeReadLocks) for case in ("incomplete","valid","expired")]
    with Path(sys.argv[1]).open("x",encoding="ascii") as output:
        json.dump(dict(cases=cases,simulatedReceipts=True,simulatedClosePermit=True,simulatedAdmission=True,
                       nativePixInsightStarted=False,canonicalAdmissionRequested=False),output,indent=2)
        output.write("\n")
