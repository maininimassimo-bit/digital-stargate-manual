"""Verify direct window capture does not accept a replacement HWND or process."""
import ctypes as ct
from ctypes import wintypes as w
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
from uuid import uuid4

HERE=Path(__file__).parent
sys.path.insert(0,str(HERE))
from applicazione import observe_spawn
from cattura_finestra import capture_original, PNG
from finestra_nativa import describe, user

user.GetForegroundWindow.restype=w.HWND
user.GetCursorPos.argtypes=[ct.POINTER(w.POINT)]
user.GetCursorPos.restype=w.BOOL


def desktop_state():
    cursor=w.POINT()
    assert user.GetCursorPos(ct.byref(cursor))
    return user.GetForegroundWindow(),cursor.x,cursor.y


def deny(window,scope,reason):
    try:
        capture_original(window,lambda:dict(window),scope)
    except ValueError as exc:
        assert str(exc)==reason, exc
    else:
        raise AssertionError("incorrect identity captured")


with tempfile.TemporaryDirectory(prefix="lab-cattura-",dir=HERE) as name:
    processes=[]
    held=[]
    try:
        for index in range(2):
            process=subprocess.Popen([sys.executable,"-I","-S","-B",str(HERE/"testimone.py"),
                "C:/Program Files/DSG-MARS-UI-v11/qt-runtime",str(Path(name)/f"{index}.png"),
                "DSG testimone cattura "+str(index),"ordinary"],stdout=subprocess.PIPE,text=True)
            processes.append(process)
            witness=observe_spawn(process)
            held.append(witness)
        frames=[json.loads(process.stdout.readline()) for process in processes]
        first,second=frames
        window={**describe(first["hwnd"],first["pid"]),"pid":first["pid"],
            "creationFiletime":str(held[0].creation),"session":held[0].session}
        scope=dict(reservation=str(uuid4()),request="testimone-cattura")
        state=desktop_state()
        read=capture_original(window,lambda:dict(window),scope)
        frame,metadata=read()
        assert frame.startswith(PNG) and struct.unpack(">II",frame[16:24])[0]>=310
        assert metadata["hwnd"]==first["hwnd"] and metadata["pid"]==first["pid"]
        metadata["pid"]=0
        assert read()[1]["pid"]==first["pid"]
        observed_unchanged=desktop_state()==state
        assert observed_unchanged
        deny({**window,"hwnd":second["hwnd"]},scope,"ZTF_CAPTURE_WORKER")
        deny({**window,"creationFiletime":str(held[0].creation+1)},scope,"ZTF_CAPTURE_WORKER")
        deny({**window,"title":"titolo alterato"},scope,"ZTF_CAPTURE_WORKER")
        print(json.dumps(dict(realFrames=2,capturePngBytes=len(frame),wrongWindowRefused=True,
            wrongProcessCreationRefused=True,wrongTitleRefused=True,foregroundAndPointerUnchangedAtChecks=observed_unchanged,
            pixInsightStarted=False)))
    finally:
        for process in processes:
            if process.poll() is None:
                process.terminate()
            process.wait(timeout=5)
        for witness in held:
            witness.close()
