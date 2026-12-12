"""Qt fixture combining the pipe client and an ordinary top-level window."""
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from time import monotonic, sleep

GUI = r"""
import json
import os
from pathlib import Path
import sys
import threading
import traceback
sys.path.insert(0,sys.argv[1])
from PySide6.QtCore import QTimer,Qt
from PySide6.QtWidgets import QApplication,QPlainTextEdit
app=QApplication([])
window=QPlainTextEdit("DECam integration witness")
window.setWindowTitle("DSG DECam testimone integrato")
window.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
window.setReadOnly(True)
window.resize(430,210)
window.show()
root=Path(sys.argv[3])
def announce():
    temp=root/"window.tmp"
    temp.write_text(json.dumps(dict(pid=os.getpid(),hwnd=int(window.winId()))),encoding="utf-8")
    temp.rename(work)
work=root/"window.json"
def pipe_worker():
    try:
        exec(compile(sys.argv[4],"<Qt fixture pipe>","exec"),{})
        (root/"wire-finished").touch()
    except Exception:
        traceback.print_exc()
        (root/"wire-error").touch()
thread=threading.Thread(target=pipe_worker,daemon=True)
thread.start()
QTimer.singleShot(100,announce)
QTimer.singleShot(27000,lambda:app.exit(41))
code=app.exec()
if (root/"wire-finished").is_file():
    thread.join(timeout=3)
raise SystemExit(code)
"""


def inspect_handle(child,original_handle,image_sha256):
    api=ct.WinDLL("kernel32",use_last_error=True)
    api.GetProcessTimes.argtypes=[w.HANDLE,*([ct.POINTER(w.FILETIME)]*4)]
    api.GetProcessTimes.restype=w.BOOL
    api.GetExitCodeProcess.argtypes=[w.HANDLE,ct.POINTER(w.DWORD)]
    api.GetExitCodeProcess.restype=w.BOOL
    clocks=[w.FILETIME() for _ in range(4)]
    code=w.DWORD()
    handle=int(child._handle)
    assert api.GetProcessTimes(handle,*(ct.byref(f) for f in clocks))
    assert api.GetExitCodeProcess(handle,ct.byref(code))
    birth,end=[str((stamp.dwHighDateTime<<32)|stamp.dwLowDateTime) for stamp in clocks[:2]]
    result=child.poll()
    return dict(state="ORIGINAL_HANDLE_RUNNING" if result is None else "ORIGINAL_HANDLE_EXIT_OBSERVED",
                sameOriginalPopenAndHandle=handle==original_handle,pid=child.pid,creationFiletime=birth,
                imageSha256=image_sha256,originalHandleExitFiletime=end,
                originalHandleExitCode=code.value,popenExitAfter=result)


def close_fixture(*,directory,read_terminal,child,facts,scope,binding_sha256,assert_live,assert_lease,
                  registry,grant,ack,full,owner,transmit,closer,window_tool,case,calls,open_locks,check_settings,signed):
    assert assert_live() and assert_lease()
    deadline=monotonic()+5
    window=directory/"window.json"
    while not window.exists():
        assert child.poll() is None and monotonic()<deadline
        sleep(.025)
    announced=json.loads(window.read_text(encoding="utf-8"))
    assert announced["pid"]==child.pid
    transmit(child,b"finish")
    while not (directory/"wire-finished").is_file():
        assert child.poll() is None and monotonic()<deadline and not (directory/"wire-error").exists()
        sleep(.025)
    image_hash=sha256(Path(facts["exe"]).read_bytes()).hexdigest()
    target=dict(operation=scope["operation"],reservation=scope["reservation"],request=scope["nonce"],
                scientificRequest=scope["request"],descriptorSha256=scope["descriptorSha256"],
                claimSha256=binding_sha256,pid=child.pid,hwnd=announced["hwnd"],session=facts["session"],
                title="DSG DECam testimone integrato",creationFiletime=facts["creationFiletime"],
                imageSha256=image_hash,registry=str(registry),acquiredSha256=grant["activeSha256"],
                originalSha256=grant["originalSha256"],callerPid=ack["callerPid"],
                parentPid=full["originalParentPid"],parentCreationFiletime=full["originalParentFiletime"])
    handle=int(child._handle)
    def observe():
        assert owner.child is child
        return inspect_handle(child,handle,image_hash)
    def wait_exit():
        child.wait(timeout=8)
        return observe()
    def authorize(expected):
        assert expected["terminalSha256"]==read_terminal()["receiptSha256"]
        try:
            with (directory/"decam-terminal-frame.png").open("r+b"): pass
        except OSError as exc:
            assert exc.winerror==32 or exc.errno==13
        else:
            raise AssertionError("Screenshot writable before close signature")
        assert calls==["issue","consume"]
        start=dict(reservation=scope["reservation"],session=scope["session"],
                   originalParentPid=full["originalParentPid"],bindingSha256=binding_sha256,startPermitConsumed=True)
        args=[shutil.which("node.exe"),"O:/BKL046-MARS-DECam-chiusura-custodita-20261203/osserva-prova.cjs",sys.executable,
              str(directory.parent),json.dumps(full),json.dumps(start),str(registry),grant["activeSha256"],
              grant["originalSha256"],image_hash]
        confirmed=subprocess.run(args,capture_output=True,check=True)
        copied=json.loads(confirmed.stdout)
        for key in ("terminalSha256","frameSha256","creationFiletime","pid","hwnd","request"):
            assert copied[key]==expected[key]
        args[-1]="0"*64
        altered=subprocess.run(args,capture_output=True)
        assert altered.returncode!=0 and b"DECAM_CLOSE_OBS_WINDOW" in altered.stderr
        calls.append("close-issued")
        return signed.channel.issue_close(expected)
    def consume(actual,expected):
        assert calls==["issue","consume","close-issued"] and all(actual[k]==v for k,v in expected.items())
        calls.append("close-consumed")
        return signed.channel.consume_close(actual,expected)
    return closer["DecamClose"](window_call=window_tool["window_call"],
                wait_window_gone=window_tool["wait_window_gone"],open_locks=open_locks).run(
                directory=directory,read_terminal=read_terminal,target=target,observe_original=observe,
                authorize=authorize,consume=consume,check_custody=assert_live,
                wait_original_exit=wait_exit,check_settings_after_exit=lambda:assert_lease() and check_settings())
