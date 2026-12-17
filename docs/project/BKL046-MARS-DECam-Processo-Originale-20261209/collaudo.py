"""Use the production Windows process owner with a test-only image."""

import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(HERE),*(str(ROOT/name) for name in (
    "BKL046-MARS-DECam-Terminale-Differenziale-20261209",
    "BKL046-MARS-DECam-Pubblicazione-Differenziale-20261209",
    "BKL046-MARS-DECam-Trasporto-Differenziale-20261209",
))]
from finestra import wait_window_gone, window_call
from processo import OwnedProcess, PIXINSIGHT, PIXINSIGHT_SHA, sha256_file
from terminale import OPERATION, digest
from trasporto import canonical


GUI = """
import sys
sys.path.insert(0,'C:/Program Files/DSG-MARS-UI-v11/qt-runtime')
from PySide6.QtCore import QTimer,Qt
from PySide6.QtWidgets import QApplication,QPlainTextEdit
app=QApplication([])
window=QPlainTextEdit('DECam original process witness')
window.setWindowTitle('DSG DECam testimone')
window.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
window.resize(430,210)
window.show()
QTimer.singleShot(28000,lambda:app.exit(41))
raise SystemExit(app.exec())
"""


def refuse(action, reason):
    try:
        action()
    except ValueError as exc:
        assert str(exc) == reason, exc
    else:
        raise AssertionError(f"Expected refusal: {reason}")


def main(output):
    python = Path(sys.executable)
    pin = sha256_file(python)
    assert pin == "c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d"
    assert sha256_file(PIXINSIGHT) == PIXINSIGHT_SHA
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    kernel.GetProcessTimes.argtypes = [wintypes.HANDLE]+[ctypes.POINTER(wintypes.FILETIME)]*4
    kernel.ProcessIdToSessionId.argtypes = [wintypes.DWORD,ctypes.POINTER(wintypes.DWORD)]
    session = wintypes.DWORD()
    assert kernel.ProcessIdToSessionId(os.getpid(),ctypes.byref(session)) and session.value>0
    stamps = [wintypes.FILETIME() for _ in range(4)]
    assert kernel.GetProcessTimes(kernel.GetCurrentProcess(),*(ctypes.byref(stamp) for stamp in stamps))
    parent_filetime = stamps[0].dwHighDateTime << 32 | stamps[0].dwLowDateTime
    reservation = str(uuid4())
    with TemporaryDirectory(prefix="decam-original-process-",dir="O:/") as folder:
        directory=Path(folder)
        registry=directory/"registry"
        registry.mkdir()
        active=canonical(dict(protocol="DSG_PI_SERIAL_V1",reservation=reservation,operation=OPERATION,
                              milestone="BKL-046",coordinatorPid=111,startedUTC="fixture"))
        original=canonical(dict(pid=os.getpid(),callerPid=os.getppid(),creationFiletime=parent_filetime))
        for leaf,raw in (("active.json",active),(reservation+"-acquired.json",active),
                         (reservation+"-original.json",original)):
            (registry/leaf).write_bytes(raw)
        scope_live=True
        owner=OwnedProcess(image=python,image_sha256=pin,session=session.value,assert_live=lambda:scope_live)
        argv=(str(python),"-I","-S","-B","-c",GUI)
        frame=directory/"fixture.png"
        with (directory/"stdout.log").open("xb") as stdout,(directory/"stderr.log").open("xb") as stderr:
            arguments=dict(cwd=directory,env=dict(os.environ),stdout=stdout,stderr=stderr)
            wrong=OwnedProcess(image=python,image_sha256="0"*64,session=session.value,assert_live=lambda:True)
            refuse(lambda:wrong.launch(argv,**arguments),"DECAM_PROCESS_IMAGE_PIN")
            assert wrong.child is None
            denied=OwnedProcess(image=python,image_sha256=pin,session=session.value,assert_live=lambda:False)
            refuse(lambda:denied.launch(argv,**arguments),"DECAM_PROCESS_ADMISSION")
            assert denied.child is None
            other=OwnedProcess(image=python,image_sha256=pin,session=session.value+1,assert_live=lambda:True)
            refuse(lambda:other.launch(argv,**arguments),"DECAM_PROCESS_SESSION")
            assert other.child is None
            owner.launch(argv,**arguments)
            child=owner.child
            try:
                refuse(lambda:owner.launch(argv,**arguments),"DECAM_PROCESS_LAUNCH_ALREADY_ATTEMPTED")
                window=owner.wait_original_window(6)
                assert window["pid"]==child.pid and window["title"]=="DSG DECam testimone"
                running=owner.inspect_handle()
                assert running["state"]=="ORIGINAL_HANDLE_RUNNING" and running["creationFiletime"]==window["creationFiletime"]
                scope_live=False
                refuse(owner.observe,"DECAM_PROCESS_ADMISSION")
                scope_live=True
                ticket={key:window[key] for key in ("pid","hwnd","session","creationFiletime","title")}
                ticket.update(operation=OPERATION,reservation=reservation,request=uuid4().hex,
                              claimSha256="7"*64,registry=str(registry),acquiredSha256=digest(active),
                              originalSha256=digest(original),callerPid=os.getppid(),parentPid=os.getpid(),
                              parentCreationFiletime=str(parent_filetime),imageSha256=pin)
                captured=window_call(ticket,frame,close=False)
                assert captured["hwnd"]==window["hwnd"]
                from time import time_ns
                expires=time_ns()//1_000_000+7000
                closed=window_call(dict(ticket,frameSha256=sha256_file(frame),expiresMs=expires),frame,close=True)
                observed=owner.wait_original_exit(6)
                assert (closed["closePosted"] is True and wait_window_gone(window["hwnd"]) and
                        observed["originalHandleExitCode"]==observed["popenExitAfter"]==0 and
                        observed["sameOriginalPopenAndHandle"] is True and
                        observed["creationFiletime"]==window["creationFiletime"])
                refuse(owner.observe,"DECAM_PROCESS_NOT_RUNNING")
            finally:
                if child.poll() is None:
                    child.kill()
                    child.wait(timeout=6)
        evidence=dict(cases=["wrongImageRefused","missingLeaseRefused","wrongSessionRefused","secondLaunchRefused",
                             "lostLeaseRefused","ordinaryWindowClosed","originalHandleExitVerified"],
                      witnessSession=session.value,exitCode=observed["originalHandleExitCode"],
                      sameOriginalHandle=True,frameSha256=sha256_file(frame),pixInsightImageReadOnlyVerified=True,
                      admissionRequested=False,pixInsightStarted=False)
    with output.open("x", encoding="ascii") as file:
        json.dump(evidence,file,indent=2)
        file.write("\n")


if __name__=="__main__":
    main(Path(sys.argv[1]))
