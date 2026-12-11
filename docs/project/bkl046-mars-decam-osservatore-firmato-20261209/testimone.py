"""Expose the identity of a test window on the current interactive desktop."""

import ctypes
from ctypes import wintypes
import json
import os
import sys

sys.path.insert(0, "C:/Program Files/DSG-MARS-UI-v11/qt-runtime")
from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import QApplication, QPlainTextEdit

app = QApplication([])
window = QPlainTextEdit("DECam Orion")
window.setWindowTitle("DSG DECam testimone grafico")
window.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
window.show()
kernel = ctypes.WinDLL("kernel32", use_last_error=True)
kernel.GetCurrentProcess.restype = wintypes.HANDLE
kernel.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
kernel.ProcessIdToSessionId.argtypes = [wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
pid = os.getpid()
session = wintypes.DWORD()
times = [wintypes.FILETIME() for _ in range(4)]
assert kernel.ProcessIdToSessionId(pid, ctypes.byref(session)) and session.value > 0
assert kernel.GetProcessTimes(kernel.GetCurrentProcess(), *(ctypes.byref(stamp) for stamp in times))
creation = str(times[0].dwHighDateTime << 32 | times[0].dwLowDateTime)
print(json.dumps(dict(pid=pid, hwnd=int(window.winId()), session=session.value, creationFiletime=creation)), flush=True)
QTimer.singleShot(20000, app.quit)
raise SystemExit(app.exec())
