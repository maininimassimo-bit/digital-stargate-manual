"""Confirm that an unrequested pose cannot block selected-pose verification."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

root,work,runtime=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
from astropy.io import fits

science=root/"BKL046-30Dor-A826-scibasic-quattro-pose-20261205"
branch=science/"ingressi-statici.json"
with tempfile.TemporaryDirectory(prefix="A826-select-pose-",dir=work) as folder:
    tmp=Path(folder)
    local=tmp/"archive/posa-01/IFU-01"
    local.mkdir(parents=True)
    file=local/"PIXTABLE_OBJECT_0001-01.fits"
    image=fits.PrimaryHDU()
    image.header["ARCFILE"]="MUSE.2014-08-19T09:10:05.503.fits"
    image.header["DATE-OBS"]="2014-08-19T09:10:05.503"
    image.header["EXTNAME"]="CHAN01"
    for side in ("LOW","HIGH"):
        image.header[f"HIERARCH ESO DRS MUSE PIXTABLE LIMITS IFU {side}"]=1
    image.writeto(file)
    (local/"riscontro.json").write_text(json.dumps({"products":{file.name:sha256(file.read_bytes()).hexdigest()}}))
    bad=tmp/"archive/posa-02/IFU-01"
    bad.mkdir(parents=True)
    (bad/"riscontro.json").write_text("deliberately invalid")
    selected=tmp/"selected.json"
    base=[sys.executable,"-I","-S","-B",str(work/"lega-prodotti.py"),str(runtime)]
    job=["lot",str(work/"inventario.json"),str(branch),str(tmp/"archive")]
    proc=subprocess.run(base+[str(selected),*job,"--pose","1"],capture_output=True,text=True)
    if proc.returncode:
        raise RuntimeError(proc.stderr)
    report=json.loads(selected.read_bytes())
    selection=[stage["inputScanPerformed"] for stage in report["stages"]]
    if (selection!=[True,False,False,False] or len(report["stages"][0]["products"])!=1
        or report["stages"][0]["missingIfus"]!=[f"{i:02}" for i in range(2,25)]
        or report["readyForControlledScipost"] or any(
            stage["readyForControlledScipost"] for stage in report["stages"])):
        raise ValueError("Selected pose result has inconsistent readiness")
    rejected=tmp/"lot.json"
    proc=subprocess.run(base+[str(rejected),*job],capture_output=True,text=True)
    if proc.returncode==0 or rejected.exists() or "JSONDecodeError" not in proc.stderr:
        raise ValueError("Full lot accepted deliberately invalid receipt")
result={"scannedPoseFlags":selection,"selectedIfusVerified":1,"incompletePoseNotReady":True,
        "fullLotRejectedDamagedUnselectedReceipt":True}
with (work/"collaudo-selezione-posa.json").open("x",encoding="utf-8",newline="\n") as out:
    json.dump(result,out,sort_keys=True,indent=2)
    out.write("\n")
print(json.dumps(result))