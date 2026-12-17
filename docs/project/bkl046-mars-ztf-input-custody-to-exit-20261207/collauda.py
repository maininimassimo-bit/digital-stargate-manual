from hashlib import sha256
import ctypes as ct
from ctypes import wintypes as w
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

HERE=Path(__file__).parent
O=Path("O:/")

def load(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError("SOURCE_PIN")
    namespace={}
    exec(compile(raw,str(path),"exec"),namespace)
    return namespace

locks=load(O/"BKL046-MARS-DECam-Gaia-custodia-v1/custodia_gaia.py",
    "8af29ef24395b2a8c3d053a9000eb4d4a4a86425ff953c50e9bce74f3ea1797d")
safe,api=locks["load_windows_io"](O/"BKL051-F06-bootstrap-compose-v1/package")
r4=load(O/"BKL046-MARS-ZTF-Catena-R4-Terminale-NTFS-v2-20261206/fonte_r4.py",
    "51b1742f1382f90c47a7674d79b35ea1391c90c955ff0d91223e3cb126871f08")
HeldInputs=runpy.run_path(str(HERE/"custodia.py"))["HeldInputs"]
kernel=r4["kernel"]

def pin_process(process):
    times=[w.FILETIME() for _ in range(4)]
    session=w.DWORD()
    if not kernel.GetProcessTimes(int(process._handle),*(ct.byref(it) for it in times)) or not kernel.ProcessIdToSessionId(process.pid,ct.byref(session)):
        raise ct.WinError(ct.get_last_error())
    return r4["ProcessWitness"](process.pid,(times[0].dwHighDateTime<<32)|times[0].dwLowDateTime,session.value)

def real_rows():
    material_raw=(O/"BKL046-rendiconto-v293-preparazione/fonti/launcherInputs.json").read_bytes()
    plan_raw=(O/"BKL046-MARS-ZTF-Ingressi-Piano-v9-20261207/candidato/piano-statico.json").read_bytes()
    assert sha256(material_raw).hexdigest()=="808d450d0f7401bf476ebe2ea21925afad32ae66ec0189e2f19229191fb28c2e"
    assert sha256(plan_raw).hexdigest()=="974d8d14180eb65727b6d55805b705a0383fc10d8f3587df2f887ec869dccb12"
    material,plan=json.loads(material_raw),json.loads(plan_raw)
    rows=[dict(path=field["inputFits"],bytes=field["reference"]["input"]["byteLength"],sha256=field["inputFitsSha256"])
          for field in plan["fields"].values()]
    rows.extend(dict(path=f"U:/coordinatore-r4-bkl046/Gaia-DR3-SP-PixInsight-small-1.0.0/{entry['name']}",
                bytes=entry["bytes"],sha256=entry["sha256"]) for entry in material["gaia"])
    mars=material["mars"]
    rows.append(dict(path=f"U:/coordinatore-r4-bkl046/MARS-DR2-download/{mars['name']}",bytes=mars["bytes"],sha256=mars["sha256"]))
    rows.append(dict(path="O:/BKL046-MARS-ZTF-SPFC-preflight-v1/curva/BKL046-ZTF-r-v1.xspd",bytes=51599,
                sha256="88bc5c5e97a7dcf91de3dc56fa9c75c75ea7f58a6e7cf5ff195bbd129a857007"))
    return rows

def child():
    return subprocess.Popen([sys.executable,"-I","-S","-B","-c","import sys; sys.stdin.buffer.read(1)"],
                            stdin=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)

def rejected(call, expected):
    try:
        call()
    except ValueError as exc:
        assert str(exc)==expected,(exc,expected)
    else:
        raise ValueError("UNEXPECTED_ACCEPTANCE")

def finish(process):
    process.stdin.close()
    assert process.wait(timeout=10)==0

def main():
    if os.environ["COMPUTERNAME"].upper()!="DSG-SHARED":
        raise ValueError("Wrong VM")
    canonical=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/active.json")
    assert not canonical.exists()
    rows=real_rows()
    held=HeldInputs(rows,safe_path=safe,api=api,live=lambda:not canonical.exists())
    held.acquire()
    original,replacement=child(),child()
    pin,other=pin_process(original),pin_process(replacement)
    try:
        held.bind_original(pin)
        rejected(lambda:held.abandon_before_launch(),"ZTF_INPUT_ABANDON_ORDER")
        rejected(lambda:held.release_after_exit(pin,lambda witness:kernel.WaitForSingleObject(witness.handle,0)==0),
                 "ZTF_INPUT_EXIT_UNPROVEN")
        finish(replacement)
        rejected(lambda:held.release_after_exit(other,lambda witness:kernel.WaitForSingleObject(witness.handle,0)==0),
                 "ZTF_INPUT_EXIT_UNPROVEN")
        held.verify()
        for item in rows:
            try:
                with Path(item["path"]).open("r+b"):
                    pass
            except PermissionError:
                continue
            raise ValueError("UNEXPECTED_WRITE_OPEN")
        finish(original)
        held.release_after_exit(pin,lambda witness:kernel.WaitForSingleObject(witness.handle,0)==0 and original.returncode==0)
        rejected(held.verify,"ZTF_INPUT_NOT_HELD")
    finally:
        for process in (original,replacement):
            if process.poll() is None:
                finish(process)
        pin.close()
        other.close()
    with tempfile.TemporaryDirectory(prefix="failed-input-",dir=HERE) as name:
        fixtures=[]
        for index in range(8):
            leaf=Path(name)/f"{index}.bin"
            data=bytes([index])
            leaf.write_bytes(data)
            fixtures.append(dict(path=leaf.as_posix(),bytes=1,sha256=sha256(data).hexdigest()))
        fixtures[-1]["sha256"]="0"*64
        failing=HeldInputs(fixtures,safe_path=safe,api=api,live=lambda:True)
        rejected(failing.acquire,"ZTF_INPUT_HASH_OR_IDENTITY")
        for item in fixtures:
            with Path(item["path"]).open("r+b"):
                pass
    assert not canonical.exists()
    print(json.dumps(dict(schema="BKL046_V9_INPUT_CUSTODY_TO_EXIT_FIXTURE",files=len(rows),
        verifiedBytes=sum(row["bytes"] for row in rows),writeOpensRejected=len(rows),actualOriginalHandle=True,
        negativeControls=["earlyRelease","differentExitedChild","abandonAfterBinding","badPinBeforeLaunch"],
        canonicalRegistryUnchanged=True,nativeAdmission=False,pixInsightStarted=False,scientificClosures=0),indent=2))


if __name__=="__main__":
    main()
