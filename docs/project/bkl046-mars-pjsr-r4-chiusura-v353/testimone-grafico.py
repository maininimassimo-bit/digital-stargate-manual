import sys

runtime, endpoint, title = sys.argv[1:]
sys.path.insert(0, runtime)
from PySide6.QtCore import QFile, QIODevice, QTimer, Qt
from PySide6.QtWidgets import QApplication, QLabel

app = QApplication([])
window = QLabel('Testimone R4 BKL-046')
window.setWindowTitle(title)
window.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
window.resize(240, 80)
window.show()

wire = bytes.fromhex(sys.stdin.readline())
file = QFile(endpoint)
flags = QIODevice.OpenModeFlag.ReadWrite | QIODevice.OpenModeFlag.ExistingOnly | QIODevice.OpenModeFlag.Unbuffered
if not file.open(flags) or file.write(wire) != len(wire) or not file.flush():
    raise SystemExit(4)
QTimer.singleShot(8000, lambda: app.exit(9))
raise SystemExit(app.exec())
