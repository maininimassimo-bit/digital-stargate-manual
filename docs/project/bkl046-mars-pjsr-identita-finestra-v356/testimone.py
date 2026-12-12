import sys

sys.path.insert(0,"C:/Program Files/DSG-MARS-UI-v11/qt-runtime")
from PySide6.QtCore import QTimer,Qt
from PySide6.QtWidgets import QApplication,QLabel

mode=sys.argv[1]
app=QApplication([])
labels=[]
for title in (["PixInsight","Seconda finestra"] if mode=="two" else ["PixInsight"]):
    item=QLabel("Testimone Qt BKL-046")
    item.setWindowTitle(title)
    item.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
    item.resize(240,80)
    item.show()
    labels.append(item)
app.processEvents()
print("READY",flush=True)
if mode=="changed":
    QTimer.singleShot(800,lambda:labels[0].setWindowTitle("Testimone rinominato"))
QTimer.singleShot(3000,app.quit)
raise SystemExit(app.exec())
