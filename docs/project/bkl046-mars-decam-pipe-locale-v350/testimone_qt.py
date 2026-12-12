import json
from pathlib import Path
import sys
runtime,endpoint,mode=sys.argv[1:]
sys.path.insert(0,runtime)
from PySide6.QtCore import QCoreApplication, QFile, QIODevice, QProcess
app=QCoreApplication([])
wire=bytes.fromhex(sys.stdin.readline())
if mode=="qfile":
    file=QFile(endpoint)
    flags=QIODevice.OpenModeFlag.ReadWrite|QIODevice.OpenModeFlag.ExistingOnly|QIODevice.OpenModeFlag.Unbuffered
    if not file.open(flags):
        print(json.dumps({"kind":"open-failed","error":file.errorString()}),flush=True)
    else:
        file.write(wire)
        file.flush()
    sys.stdin.readline()
else:
    helper=r"""
from multiprocessing.connection import Client
import sys
with Client(sys.argv[1],family="AF_PIPE") as pipe:
    pipe.send_bytes(bytes.fromhex(sys.argv[2]))
    if pipe.poll(3):
        assert pipe.recv_bytes(64)==b"fixture-ack"
"""
    sub=QProcess()
    sub.start(sys.executable,["-I","-S","-B","-c",helper,endpoint,wire.hex()])
    if not sub.waitForStarted(2500):
        raise SystemExit(4)
    if not sub.waitForFinished(6000):
        sub.kill()
        sub.waitForFinished(1000)
        raise SystemExit(5)
    sys.stdin.readline()
    raise SystemExit(sub.exitCode())