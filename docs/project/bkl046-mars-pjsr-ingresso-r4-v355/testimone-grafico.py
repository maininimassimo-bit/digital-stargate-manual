from hashlib import sha256
import json
import sys

runtime, source, digest, title = sys.argv[1:]
sys.path.insert(0, runtime)
from PySide6.QtCore import QFile, QIODevice, QTimer, Qt
from PySide6.QtWidgets import QApplication, QLabel

if sys.stdin.buffer.readline()!=b"read-entry\n":
    raise SystemExit(5)
script=QFile(source)
if not script.open(QIODevice.OpenModeFlag.ReadOnly):
    raise SystemExit(6)
raw=bytes(script.read(65537))
script.close()
if not 0<len(raw)<=65536 or sha256(raw).hexdigest()!=digest:
    raise SystemExit(6)
invocation=raw.splitlines()[-1].decode("ascii")
prefix="sendDecamPipeWitness("
if not invocation.startswith(prefix) or not invocation.endswith(");"):
    raise SystemExit(6)
endpoint, wire = json.loads("["+invocation[len(prefix):-2]+"]")
if not endpoint.startswith(r"\\.\pipe\BKL046-MARS-PIPE-"):
    raise SystemExit(6)

app = QApplication([])
window = QLabel('Testimone R4 BKL-046')
window.setWindowTitle(title)
window.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
window.resize(240, 80)
window.show()

wire = wire.encode("ascii")
file = QFile(endpoint)
flags = QIODevice.OpenModeFlag.ReadWrite | QIODevice.OpenModeFlag.ExistingOnly | QIODevice.OpenModeFlag.Unbuffered
if not file.open(flags) or file.write(wire) != len(wire) or not file.flush():
    raise SystemExit(4)
QTimer.singleShot(8000, lambda: app.exit(9))
raise SystemExit(app.exec())
