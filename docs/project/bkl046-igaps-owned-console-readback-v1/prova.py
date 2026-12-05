import json
from pathlib import Path
import sys
from hashlib import sha256
from zipfile import ZipFile
from time import monotonic,sleep

base,template,arch,console_source,owned,ui_source,out=map(Path,sys.argv[1:])
modules=out/"modules"
modules.mkdir()
def pinned(path,h):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==h,path
    return raw
pinned(arch,"4a87f2362de5b877839cef4837bb9ab625bbcf031e8962df94b174a4bca44775")
with ZipFile(arch) as z:
    for f in ("harness.py","testimone.py","capture_worker.py","window_actions.py","window_identity.py","native_identity.py"):
        raw=(template/f).read_bytes()
        assert raw==z.read("moduli/"+f),f
        (modules/f).write_bytes(raw)
for directory,name,pin in (
    (console_source,"owned_console.py","5031bea533450a853cd27ec6b7a018d1701ef6714ff68f5f78ff75a1b1625e18"),
    (console_source,"read-window-text.ps1","814182c60bcb0c84b7325ce4ffb8abf8ebcdccc7e78fcaa2969b7660c277318a"),
    (owned,"owned_window.py","825ae0c43eb89ecaa8c16f4c791cb3d6036a29963952514609c05c52755abc1f")):
    (modules/name).write_bytes(pinned(directory/name,pin))
(modules/"supervisor_ui.py").write_bytes(ui_source.read_bytes())
fixture=modules/"testimone.py"
text=fixture.read_text()
needle='windows=[attach(create())]'
assert needle in text
insert='''windows=[attach(create())]
def edit(text):
    return u.CreateWindowExW(0,"EDIT",text,0x50000844,5,5,130,50,
                            windows[0],None,None,None)
transcript=(state/"console.txt").read_text(encoding="utf-8")
control=edit(transcript)
if not control:
    raise c.WinError(c.get_last_error())
u.SetWindowTextW.argtypes=[w.HWND,w.LPCWSTR]
u.SetWindowTextW.restype=w.BOOL
'''
text=text.replace(needle,insert).replace('end=time.monotonic()+20.','end=time.monotonic()+90.')
loop='    while u.PeekMessageW(c.byref(msg),None,0,0,1):'
assert loop in text
text=text.replace(loop,'''    update=state/"console-next.txt"
    if update.exists() and not (state/"console-updated").exists():
        if not u.SetWindowTextW(control,update.read_text(encoding="utf-8")):
            raise c.WinError(c.get_last_error())
        (state/"console-updated").touch()
'''+loop)
fixture.write_text(text,encoding="utf-8")
sys.path[:0]=[str(base),str(modules)]
from harness import launch
from supervisor_ui import IgapsWindow
from terminal_console import BoundConsole,PREFIX
from window_identity import Windows
def encode(x):
    return json.dumps(x,sort_keys=True,separators=(",",":")).encode()
def pin(x):
    return sha256(x).hexdigest()

result={}
for mode in ("positive","duplicate","foreignOnly","changed"):
    first=modules/f"fixture-{mode}-original"
    other=modules/f"fixture-{mode}-other"
    item=out/mode
    for folder in (first,other,item):
        folder.mkdir()
    values=dict(requestId="10000000-1000-4000-9000-000000000001",
                 reservation="20000000-2000-4000-9000-000000000001",
                 subjectSha256="c"*64,admissionBindingSha256="d"*64,inventorySha256="b"*64)
    marker=PREFIX+" ".join(values[k] for k in ("requestId","reservation","subjectSha256",
                                                "admissionBindingSha256","inventorySha256"))
    transcript="fixture console\n"+marker
    expected={"duplicate":"IGAPS_CONSOLE_WRONG_OR_DUPLICATE_MARKER",
              "foreignOnly":"IGAPS_CONSOLE_TERMINAL_MISSING_OR_AMBIGUOUS",
              "changed":"IGAPS_CONSOLE_CHANGED_BEFORE_CLOSE"}.get(mode)
    text={"duplicate":transcript+"\n"+marker,"foreignOnly":"fixture without marker"}.get(mode,transcript)
    (first/"console.txt").write_text(text,encoding="utf-8")
    (other/"console.txt").write_text(transcript,encoding="utf-8")
    original,proof=launch(first,"visible-original")
    foreign=None
    try:
        foreign,_=launch(other,"visible-foreign")
        identity=dict(pid=proof["pid"],creationFiletime=proof["creationFiletime"],
                      sessionId=Windows().session(proof["pid"]),windowId=hex(proof["windows"][0]))
        seal=encode(dict(schema="BKL046_IGAPS_NUMERICAL_SEAL_V1",bindingSha256="a"*64,
                         manifestSha256=values["inventorySha256"],images=2660))
        context=dict(values,storageBindingSha256="a"*64,sealSha256=pin(seal),process=identity)
        driver=BoundConsole(IgapsWindow(original,context,lambda:seal),context)
        accepted=False
        try:
            captured=driver.capture()
            assert captured["console"].decode().replace("\r\n","\n")==transcript
            assert captured["observation"]["windowId"]==identity["windowId"]
            if mode=="changed":
                (first/"console-next.txt").write_text(transcript+"\nchanged after capture",encoding="utf-8")
                deadline=monotonic()+3
                while not (first/"console-updated").exists() and monotonic()<deadline:
                    sleep(.02)
                assert (first/"console-updated").exists()
            exit=driver.close()
            assert expected is None
            assert exit["sameHandle"] and exit["normalClose"] and exit["code"]==0
            (item/"exit.json").write_bytes(encode(exit))
            (item/"console.txt").write_bytes(captured["console"])
            (item/"frame.bmp").write_bytes(captured["frame"])
            (item/"context.json").write_bytes(encode(context))
            (item/"observation.json").write_bytes(encode(captured["observation"]))
            (item/"seal.json").write_bytes(seal)
            accepted=True
        except ValueError as failure:
            assert str(failure)==expected,(mode,str(failure))
            assert not (first/"wm-close.json").exists() and not original._facts()["exited"]
        assert not foreign._facts()["exited"] and not (other/"wm-close.json").exists()
        result[mode]=dict(accepted=accepted,foreignUnaffected=True,reason=expected)
    finally:
        for guard,folder in ((original,first),(foreign,other)):
            if guard and not guard._facts()["exited"]:
                (folder/"close").touch()
                assert guard.wait(5)["exitCode"]==0
(out/"riepilogo.json").write_bytes(encode(dict(cases=result,realWindowsEditText=True,
    sameOriginalWindowCaptureAndClose=True,pixInsightStarted=False,actualPixInsightProviderQualified=False)))
