"""Visible, non-activating Qt witness for one ordinary close."""
import json
import os
import sys

runtime, frame, title, mode=sys.argv[1:]
sys.path.insert(0,runtime)
from PySide6.QtCore import QTimer,Qt
from PySide6.QtWidgets import QApplication,QLabel

app=QApplication([])
class Witness(QLabel):
    def closeEvent(self,event):
        if mode=="ignored":
            event.ignore()
            return
        super().closeEvent(event)

window=Witness("Testimone BKL-046 MARS/ZTF – chiusura ordinaria")
window.setWindowTitle(title)
window.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
window.resize(310,96)
window.show()

def publish():
    image=window.grab()
    if image.isNull() or not image.save(frame,"PNG"):
        raise SystemExit(4)
    print(json.dumps(dict(pid=os.getpid(),hwnd=int(window.winId()))),flush=True)

QTimer.singleShot(100,publish)
QTimer.singleShot(7000,lambda:app.exit(9))
raise SystemExit(app.exec())