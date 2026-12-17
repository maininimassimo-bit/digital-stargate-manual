"""Check the real first-pose prior report and reject mismatched reuse."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

root,work,runtime=map(Path,sys.argv[1:])
script=work/"lega-prodotti.py"
science=root/"BKL046-30Dor-A826-scibasic-quattro-pose-20261205"
branch=science/"ingressi-statici.json"
original=work/"riscontro-pose-selezione-reale-01.json"
pin=sha256(original.read_bytes()).hexdigest()
prior=json.loads(original.read_bytes())
observed=json.loads((work/"riscontro-prima-posa-riuso.json").read_bytes())
if (observed["priorPoseReportSha256"]!=pin
    or not observed["stages"][0]["hashesReusedFromVerifiedReport"]
    or observed["stages"][0]["products"]!=prior["stages"][0]["products"]
    or len(observed["stages"][0]["products"])!=24
    or observed["readyForControlledScipost"] or observed["stages"][0]["readyForControlledScipost"]):
    raise ValueError("Reused report changed evidence or readiness")
with tempfile.TemporaryDirectory(prefix="A826-prior-report-",dir=work) as base:
    tmp=Path(base)
    shadow=tmp/"archive"
    staged=shadow/"posa-01/IFU-01"
    staged.mkdir(parents=True)
    name="PIXTABLE_OBJECT_0001-01.fits"
    (staged/name).write_bytes(b"truncated")
    original_receipt=science/"base-scientifica/posa-01/IFU-01/riscontro.json"
    (staged/"riscontro.json").write_bytes(original_receipt.read_bytes())
    cases={}
    for name,pose,archive,digest,expected in (
        ("wrongDigest",1,science/"base-scientifica","0"*64,"Prior pose report digest differs"),
        ("wrongPose",2,science/"base-scientifica",pin,"does not bind selected pose and inventory"),
        ("truncatedArchive",1,shadow,pin,"prior receipt and archived table differ"),
    ):
        out=tmp/(name+".json")
        task=[sys.executable,"-I","-S","-B",str(script),str(runtime),str(out),"lot",
              str(work/"inventario.json"),str(branch),str(archive),"--pose",str(pose),
              "--prior-pose-report",str(original),digest]
        proc=subprocess.run(task,capture_output=True,text=True)
        if proc.returncode==0 or out.exists() or expected not in proc.stderr:
            raise ValueError(f"{name} unexpectedly passed: {proc.stderr}")
        cases[name]={"rejected":True}
result={"reusedVerifiedFirstPoseIfus":24,"needsVerifiedSky":True,"cases":cases}
with (work/"collaudo-riuso-rapporto-posa.json").open("x",encoding="utf-8",newline="\n") as out:
    json.dump(result,out,sort_keys=True,indent=2)
    out.write("\n")
print(json.dumps(result))