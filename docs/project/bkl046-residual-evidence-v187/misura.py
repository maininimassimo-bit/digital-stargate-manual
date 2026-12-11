"""Verify a layout receipt before closing a real owned Windows witness."""
import ctypes
from ctypes import wintypes as wt
from hashlib import sha256
import json
from pathlib import Path
from struct import iter_unpack
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parent
CANONICAL=Path(r"K:\DigitalStarGate\pixinsight-coordination-20261114-r1")


def require(value,label):
    if not value:
        raise ValueError(label)


def sha(raw):
    return sha256(raw).hexdigest()


def put(path,raw):
    with path.open("xb") as stream:
        stream.write(raw)
        stream.flush()


def record(path,value):
    put(path,(json.dumps(value,indent=2,sort_keys=True)+"\n").encode())


def observe_ready(child,dir):
    end=time.monotonic()+6
    while time.monotonic()<end:
        require(child.poll() is None,"real witness exited before readiness")
        try:
            return json.loads((dir/"ready.json").read_bytes())
        except (FileNotFoundError,json.JSONDecodeError):
            time.sleep(0.015)
    raise RuntimeError("witness view readiness expired")


def foreground():
    api=ctypes.WinDLL("user32",use_last_error=True)
    api.GetForegroundWindow.restype=wt.HWND
    return api.GetForegroundWindow()


def verify_output(dir,lease,identity,receipt_pin):
    raw=(dir/"terminal.json").read_bytes()
    require(sha(raw)==receipt_pin,"layout terminal digest")
    receipt=json.loads(raw)
    require(receipt["reservation"]==lease and receipt["identity"]==identity,"layout terminal identity")
    layout=(dir/"layout.f32le").read_bytes()
    require(len(layout)==12 and sha(layout)==receipt["layoutSha256"] and
            layout.hex()=="0000803f000000800000003e","layout evidence changed")
    return raw


def scenario(base,name,guard,spec,layout):
    from native_identity import OriginalHandleWitness
    from window_actions import OwnedWindow
    from types import SimpleNamespace
    state=base/name
    state.mkdir()
    witness=ROOT/("fixture-"+base.name+"-"+name)
    witness.mkdir()
    guardian=child=None
    try:
        guardian=guard["start"]([ROOT/"guardian.py","--guardian",CANONICAL,state])
        events=guard["ready"](guardian.stdout)
        lease=guard["receive"](events,"LEASE_READY")["reservation"]
        focus=foreground()
        child=subprocess.Popen([sys.executable,"-I","-B","-S",str(ROOT/"testimone.py"),str(witness),"owned"],
            stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,
            creationflags=subprocess.CREATE_NO_WINDOW)
        observed=OriginalHandleWitness(SimpleNamespace(child=child))
        # Bind early while the GUI initializes, using the original handle.
        guard["send"](guardian,dict(command="BIND_ORIGINAL",pid=child.pid,
                                   creationFiletime=observed.identity["creationFiletime"]))
        bound=guard["receive"](events,"ORIGINAL_BOUND")
        require(bound["pid"]==child.pid and bound["creationFiletime"]==observed.identity["creationFiletime"],
                "R4 original handle")
        active=(state/"active.json").read_bytes()
        ready=observe_ready(child,witness)
        observed.verify_ready({key:ready[key] for key in ("pid","creationFiletime")})
        window=OwnedWindow(observed)
        require(ready["windows"]==[window.identity["hwnd"]],"one owned visible witness only")
        require(foreground()==focus,"nonactivating witness changed foreground")

        put(witness/"layout.f32le",layout)
        receipt=dict(reservation=lease,identity=observed.identity,layoutSha256=sha(layout))
        if name=="wrong-window-receipt":
            receipt["identity"]=dict(observed.identity,pid=observed.identity["pid"]+1)
        record(witness/"terminal.json",receipt)
        pin=sha((witness/"terminal.json").read_bytes())
        if name=="wrong-layout":
            (witness/"layout.f32le").write_bytes(bytes(12))
        refusal=None
        try:
            receipt_raw=verify_output(witness,lease,observed.identity,pin)
        except ValueError as err:
            refusal=str(err)
        if name=="success":
            require(refusal is None,"unexpected layout refusal")
            bitmap=window.capture_bmp()
            colors={v[:3] for v in iter_unpack("4B",bitmap[54:])}
            require(bitmap[:2]==b"BM" and (0x28,0x53,0xb6) in colors and (0x90,0xda,0x33) in colors,
                    "capture belongs to the expected painted witness")
            put(witness/"capture.bmp",bitmap)
            require((witness/"capture.bmp").read_bytes()==bitmap and
                    verify_output(witness,lease,observed.identity,pin)==receipt_raw and
                    (state/"active.json").read_bytes()==active,
                    "capture and identical active evidence before close")
            window.request_close_once()
            require(child.wait(timeout=6)==0 and observed._facts()["exitCode"]==0,
                    "original process normal exit")
            require(json.loads((witness/"wm-close.json").read_bytes())["hwnd"]==window.identity["hwnd"],
                    "only the bound window received WM_CLOSE")
            guard["send"](guardian,dict(command="RELEASE"))
            guard["receive"](events,"LEASE_RELEASED")
            require(guardian.wait(timeout=15)==0 and not (state/"active.json").exists(),
                    "isolated release")
        else:
            require(refusal=={"wrong-window-receipt":"layout terminal identity",
                              "wrong-layout":"layout evidence changed"}[name],"exact early refusal")
            require(not (witness/"capture.bmp").exists() and not (witness/"wm-close.json").exists() and
                    observed._facts()["exited"] is False,"foreign or unverified window left intact")
            # Finish the private witness through its own test protocol. No window message is sent.
            put(witness/"close",b"test complete")
            require(child.wait(timeout=6)==0,"private fixture exit")
            guardian.stdin.close()
            require(guardian.wait(timeout=15)==3 and (state/"active.json").read_bytes()==active and
                    not (state/(lease+"-released.json")).exists(),"isolated lease retained")
        return dict(windowIdentityVerified=True,markedReceiptRefusal=refusal,
                    captured=name=="success",normalCloseObserved=name=="success",
                    released=name=="success",retained=name!="success",foregroundAtBindingUnchanged=True)
    finally:
        if child and child.poll() is None:
            if not (witness/"close").exists():
                put(witness/"close",b"owned fixture cleanup")
            child.wait(timeout=10)
        if guardian:
            guard["cleanup"](guardian)


def main():
    output=Path(sys.argv[1]).resolve()
    require(output.parent==ROOT and output.name in ("prova","replay"),"isolated window test root")
    raw=(ROOT/"protocollo.json").read_bytes()
    spec=json.loads(raw)
    for name,pin in spec["files"].items():
        require(sha((ROOT/name).read_bytes())==pin,"frozen component "+name)
    layout=Path(spec["sourceLayout"]).read_bytes()
    require(sha(layout)==spec["sourceLayoutSha256"],"previous disk witness pin")
    sys.path.insert(0,str(ROOT))
    guard={"__name__":"qualified_guardian_fixtures","__file__":str(ROOT/"guardian.py")}
    code=(ROOT/"guardian.py").read_bytes()
    exec(compile(code,str(ROOT/"guardian.py"),"exec"),guard)
    results={name:scenario(output,name,guard,spec,layout) for name in spec["scenarios"]}
    report=dict(schema="BKL046_DRIZZLE_LAYOUT_WINDOW_ISOLATED_V1",protocolSha256=sha(raw),
                scenarios=results,actualWindowsAndProcesses=True,layoutReceiptSynthetic=True,
                canonicalRegistryAccessed=False,nativeExecutions=0,scientificClosures=0,
                admissionRequested=False)
    record(output/"riepilogo.json",report)
    print(json.dumps(report,sort_keys=True))


if __name__=="__main__":
    main()
