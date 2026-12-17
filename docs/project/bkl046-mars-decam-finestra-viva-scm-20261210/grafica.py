"""Publish evidence from a disposable window in the interactive session."""

import ctypes
from ctypes import wintypes
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

sys.path.insert(0,"C:/Program Files/DSG-MARS-UI-v11/qt-runtime")
from PySide6.QtCore import QTimer,Qt
from PySide6.QtWidgets import QApplication,QPlainTextEdit

base=Path(sys.argv[1])
sys.path.insert(0,str(Path(__file__).resolve().parent))
from testimone import allow_peer_query

allow_peer_query(sys.argv[2])
app=QApplication([])
window=QPlainTextEdit("DECam Orion. Testimone della finestra originale.")
window.setWindowTitle("DSG DECam testimone grafico")
window.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
window.resize(430,210)
window.show()
kernel=ctypes.WinDLL("kernel32",use_last_error=True)
kernel.GetCurrentProcess.restype=wintypes.HANDLE
kernel.GetProcessTimes.argtypes=[wintypes.HANDLE]+[ctypes.POINTER(wintypes.FILETIME)]*4
kernel.ProcessIdToSessionId.argtypes=[wintypes.DWORD,ctypes.POINTER(wintypes.DWORD)]
pid=os.getpid()
session=wintypes.DWORD()
times=[wintypes.FILETIME() for _ in range(4)]
assert kernel.ProcessIdToSessionId(pid,ctypes.byref(session)) and session.value>0
assert kernel.GetProcessTimes(kernel.GetCurrentProcess(),*(ctypes.byref(stamp) for stamp in times))
creation=str(times[0].dwHighDateTime<<32 | times[0].dwLowDateTime)

def publish():
    frame=base/"frame.png"
    assert not frame.exists() and window.grab().save(str(frame),"PNG")
    digest=sha256(frame.read_bytes()).hexdigest()
    print(json.dumps(dict(pid=pid,hwnd=int(window.winId()),session=session.value,creationFiletime=creation,
                          parentPid=os.getppid(),frameSha256=digest)),flush=True)

timer=QTimer()
timer.timeout.connect(lambda: app.quit() if (base/"close-witness.flag").is_file() else None)
timer.start(80)
QTimer.singleShot(100,publish)
QTimer.singleShot(45000,lambda:app.exit(41))
raise SystemExit(app.exec())
