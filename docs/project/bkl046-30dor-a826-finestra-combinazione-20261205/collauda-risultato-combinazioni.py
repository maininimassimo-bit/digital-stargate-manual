"""Check A826 result readback with real ESO reference voxels in a simulated guest TAR."""
from hashlib import file_digest
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile

root,work,runtime=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
import numpy as np
from astropy.io import fits


def h(path):
    with path.open("rb") as source:
        return file_digest(source,"sha256").hexdigest()


def write(path,payload):
    path.write_text(json.dumps(payload),encoding="utf-8")


cases={"all":[1,2,3,4]} | {f"without{i}":[n for n in range(1,5) if n!=i] for i in range(1,5)}
grid=work/"griglia-eso-verificata"
cube=grid/"eso-reference-window.fits"
results={}
with tempfile.TemporaryDirectory(prefix="collaudo-risultato-",dir=work) as base:
    tmp=Path(base)
    fixture=tmp/"fixture"
    fixture.mkdir()
    delivery=tmp/"consegna-combinazione.json"
    write(delivery,{"scope":"simulated shipment"})
    receiver=fixture/"ricezione-combinazione.json"
    write(receiver,{"inputReceiptSha256":h(delivery),"verifiedMembers":14,"cases":cases,"combineExecuted":False})
    claim={}
    for name,ids in cases.items():
        dest=fixture/name
        dest.mkdir()
        log=dest/"execution.log"
        log.write_text("Simulated recipe output",encoding="utf-8")
        shutil.copyfile(cube,dest/"DATACUBE_FINAL.fits")
        fits.PrimaryHDU(np.arange(4).reshape(2,2)).writeto(dest/"IMAGE_FOV_0001.fits")
        fits.PrimaryHDU(np.arange(4)).writeto(dest/"PIXTABLE_COMBINED.fits")
        claim[name]={"tableOrder":ids,"products":{path.name:{"sha256":h(path),"bytes":path.stat().st_size}
                    for path in dest.glob("*.fits")},"executionLogSha256":h(log),"exitCode":0}
        write(dest/"riscontro-ricetta.json",claim[name])
    write(fixture/"riscontro-combinazione.json",{
        "guestReadbackReceiptSha256":h(receiver),
        "runtime":{"pluginSha256":"a3ec0729ffacc9ff3221ce2c647484a55d0340920e25d24387704a5d964ceee3"},
        "combineExecuted":True,"cases":claim})
    disk=tmp/"results.raw"
    with tarfile.open(disk,"w",format=tarfile.PAX_FORMAT) as tar:
        for path in sorted(fixture.rglob("*")):
            if path.is_file():
                tar.add(path,arcname=path.relative_to(fixture).as_posix(),recursive=False)
    markers=[f"DSG_A826_COMBINE_CASE_OK {case}" for case in cases]
    checksum=h(disk)
    size=disk.stat().st_size
    with disk.open("ab") as tail:
        tail.write(b"\0"*1024)

    def verify(case,lines,hash_value,error=None):
        serial=tmp/f"{case}.log"
        serial.write_text("\n".join([*lines,f"DSG_A826_COMBINE_RESULT {size} {hash_value}",
                                    "DSG_A826_COMBINE_OK"])+"\n",encoding="utf-8")
        dest=tmp/case
        call=subprocess.run([sys.executable,"-I","-S","-B",str(work/"rileggi-combinazioni.py"),
                             str(root),str(runtime),str(serial),str(disk),str(delivery),h(delivery),
                             str(grid),str(dest)],capture_output=True,text=True)
        if error is not None:
            if call.returncode==0 or dest.exists() or error not in call.stderr:
                raise ValueError(f"{case} unexpectedly passed: {call.stderr}")
            results[case]={"rejectedBeforeArchive":True}
            return
        if call.returncode:
            raise RuntimeError(call.stderr)
        proof=json.loads((dest/"verifica-combinazioni.json").read_bytes())
        if proof["verifiedMembers"]!=27 or set(proof["cases"])!=set(cases):
            raise ValueError("Incomplete fixture readback")
        for name in cases:
            comparison=json.loads((dest/name/"confronto-eso.json").read_bytes())
            effect=comparison["contrastByRegionAndSideChannel"]["target25"]["1"]["difference"]
            if effect["n"]!=25 or effect["maxAbs"]!=0:
                raise ValueError(f"{name}: different historical baseline")
        results[case]={"members":proof["verifiedMembers"],"comparedCases":len(proof["cases"])}
    verify("complete",markers,checksum)
    verify("wrongDigest",markers,"0"*64,"Guest result digest")
    verify("missingCase",markers[:-1],checksum,"five ordered completions")
with (work/"collaudo-risultato-combinazioni.json").open("x",encoding="utf-8",newline="\n") as out:
    json.dump({"scope":"archived ESO voxels with simulated guest products and markers","cases":results},
               out,sort_keys=True,indent=2)
    out.write("\n")
print(json.dumps(results))