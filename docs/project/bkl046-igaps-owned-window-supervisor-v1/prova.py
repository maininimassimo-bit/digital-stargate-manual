import io
import json
from pathlib import Path
import shutil
import sys
from hashlib import sha256
from zipfile import ZipFile

base,source,kit,out=map(Path,sys.argv[1:])
expected="4a87f2362de5b877839cef4837bb9ab625bbcf031e8962df94b174a4bca44775"
assert sha256(source.read_bytes()).hexdigest()==expected
needed=("capture_worker.py","window_actions.py","window_identity.py",
        "native_identity.py","harness.py","testimone.py")
modules=out/"modules"
modules.mkdir()
with ZipFile(source) as z:
    for f in needed:
        raw=(kit/f).read_bytes()
        choices=[n for n in z.namelist() if n=="moduli/"+f]
        assert len(choices)==1 and z.read(choices[0])==raw,(f,choices)
        (modules/f).write_bytes(raw)
sys.path[:0]=[str(base),str(modules)]
from harness import launch
from supervisor_ui import IgapsWindow
from window_identity import Windows

def pin(raw):
    return sha256(raw).hexdigest()

def encode(value):
    return json.dumps(value,sort_keys=True,separators=(",",":")).encode()

def reject(callback,reason):
    try:
        callback()
    except ValueError as error:
        assert str(error)==reason
    else:
        raise AssertionError(reason)

reports={}
for mode in ("positive","foreign","changedSeal","wrongCapture","samePidOtherBirth"):
    item=out/mode
    item.mkdir()
    first,second=modules/f"fixture-{mode}-original",modules/f"fixture-{mode}-foreign"
    first.mkdir()
    second.mkdir()
    orig,orig_proof=launch(first,"visible-original")
    foreign=None
    try:
        foreign,other=launch(second,"visible-foreign")
        identity=dict(pid=orig_proof["pid"],creationFiletime=orig_proof["creationFiletime"],
                      sessionId=Windows().session(orig_proof["pid"]),
                      windowId=hex(orig_proof["windows"][0]))
        seal=dict(schema="BKL046_IGAPS_NUMERICAL_SEAL_V1",bindingSha256="a"*64,
                  manifestSha256="b"*64,images=2660)
        target=item/"seal.json"
        target.write_bytes(encode(seal))
        context=dict(requestId="10000000-1000-4000-9000-000000000001",
                     reservation="20000000-2000-4000-9000-000000000001",
                     subjectSha256="c"*64,admissionBindingSha256="d"*64,
                     sealSha256=pin(target.read_bytes()),storageBindingSha256=seal["bindingSha256"],
                     inventorySha256=seal["manifestSha256"],process=identity)
        if mode=="samePidOtherBirth":
            bad=context|{"process":identity|{"creationFiletime":str(int(identity["creationFiletime"])+1)}}
            reject(lambda:IgapsWindow(orig,bad,target.read_bytes),"IGAPS_UI_PROCESS_BINDING")
        else:
            driver=IgapsWindow(orig,context,target.read_bytes)
            if mode=="foreign":
                reject(lambda:driver.capture(context,identity|{"windowId":hex(other["windows"][0])}),
                       "IGAPS_UI_WINDOW_SCOPE")
            else:
                frame=driver.capture(context,identity)
                (item/"frame.bmp").write_bytes(frame)
                offset=int.from_bytes(frame[10:14],"little")
                colors={tuple(frame[i:i+3]) for i in range(offset,len(frame),4)}
                assert (0x28,0x53,0xb6) in colors and (0xeb,0xa4,0x27) not in colors
                if mode=="changedSeal":
                    target.write_bytes(encode(seal|{"images":2659}))
                    reject(lambda:driver.close(context,identity,pin(frame)),"IGAPS_UI_SEAL_PIN")
                elif mode=="wrongCapture":
                    reject(lambda:driver.close(context,identity,"0"*64),"IGAPS_UI_CAPTURE_PIN")
                else:
                    end=driver.close(context,identity,pin(frame))
                    assert end["sameHandle"] and end["normalClose"] and end["code"]==0
                    assert json.loads((first/"wm-close.json").read_bytes())=={"hwnd":orig_proof["windows"][0]}
                    reject(lambda:driver.close(context,identity,pin(frame)),"IGAPS_UI_CLOSE_ALREADY_ATTEMPTED")
                    (item/"exit.json").write_bytes(encode(end))
        if mode!="positive":
            assert not orig._facts()["exited"] and not (first/"wm-close.json").exists()
        assert not foreign._facts()["exited"] and not (second/"wm-close.json").exists()
        reports[mode]=dict(originalClosedNormally=mode=="positive",foreignUnaffected=True,
                           originalExitOnRetainedHandle=mode=="positive")
    finally:
        for guard,directory in ((orig,first),(foreign,second)):
            if guard and not guard._facts()["exited"]:
                (directory/"close").touch()
                assert guard.wait(5)["exitCode"]==0
summary=dict(cases=reports,realInteractiveWindows=True,syntheticNumericSeal=True,pixInsightStarted=False)
(out/"riepilogo.json").write_bytes(encode(summary))
