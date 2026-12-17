"""Check attribution against known perturbations on the archived ESO window."""
from hashlib import file_digest
import json
from pathlib import Path
import subprocess
import sys
import tempfile

work,runtime=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
from astropy.io import fits


def h(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def write(path,payload):
    path.write_text(json.dumps(payload),encoding="utf-8")


grid=work/"griglia-eso-verificata"
gridsha=h(grid/"ricevuta-griglia.json")
historical=grid/"eso-reference-window.fits"
histsha=h(historical)
deltas={"all":7,"without1":0,"without2":14,"without3":7,"without4":7}
with tempfile.TemporaryDirectory(prefix="collaudo-effetto-posa-",dir=work) as base:
    tmp=Path(base)
    cases={}
    for name,value in deltas.items():
        dest=tmp/name
        dest.mkdir()
        candidate=dest/"DATACUBE_FINAL.fits"
        with fits.open(historical,memmap=False) as copy:
            copy["DATA"].data[5,286:291,222:227]+=value
            if name=="without3":
                copy["STAT"].data[5,288,224]=float("nan")
            copy.writeto(candidate,checksum=True)
        proof=dest/"confronto-eso.json"
        write(proof,{"gridReceiptSha256":gridsha,"historicalWindowSha256":histsha,"candidateSha256":h(candidate)})
        omit=int(name[-1]) if name!="all" else None
        cases[name]={"tableOrder":[i for i in range(1,5) if i!=omit],
                     "products":{candidate.name:{"sha256":h(candidate)}},"comparisonSha256":h(proof)}
    receipt=tmp/"verifica-combinazioni.json"
    write(receipt,{"verifiedMembers":27,"cases":cases})
    proof=tmp/"attribution.json"
    cmd=[sys.executable,"-I","-S","-B",str(work/"attribuisci-contrasto-posa.py"),
         str(runtime),str(grid),str(tmp),h(receipt),str(proof)]
    check=subprocess.run(cmd,capture_output=True,text=True)
    if check.returncode:
        raise RuntimeError(check.stderr)
    report=json.loads(proof.read_bytes())["regions"]["target25"]
    if report["baselineValid"]!=25 or report["allSixValid"]!=24:
        raise ValueError(f"Different shared support: {report}")
    for method in report["bySides"].values():
        if abs(method["fullEsoResidualOnShared"]["median"]-7)>.05:
            raise ValueError("Full residual differs")
        for i,expected in enumerate((-7,7,0,0),1):
            subset=method["exclude"][str(i)]
            if (subset["lostRelativeToAll"]!=int(i==3)
                or abs(subset["signedShiftOnShared"]["median"]-expected)>.05
                or abs(subset["absoluteEsoResidualChangeOnShared"]["median"]-expected)>.05):
                raise ValueError(f"Wrong pose effect for exclusion {i}")
    corrupted=tmp/"without4/DATACUBE_FINAL.fits"
    with corrupted.open("ab") as stream:
        stream.write(b"\0")
    negative=tmp/"rejected.json"
    check=subprocess.run(cmd[:-1]+[str(negative)],capture_output=True,text=True)
    if check.returncode==0 or negative.exists() or "data differs from readback receipt" not in check.stderr:
        raise ValueError("Altered candidate cube was accepted")

case=report["bySides"]["1"]["exclude"]
summary={"scope":"historical cutout with four simulated leave-one-out cases",
         "baselineValid":report["baselineValid"],"allSixValid":report["allSixValid"],
         "medianContrastShifts":[case[str(i)]["signedShiftOnShared"]["median"] for i in range(1,5)],
         "lostRelativeToAll":[case[str(i)]["lostRelativeToAll"] for i in range(1,5)],
         "changedCubeRejected":True}
with (work/"collaudo-attribuzione-posa.json").open("x",encoding="utf-8",newline="\n") as out:
    json.dump(summary,out,sort_keys=True,indent=2)
    out.write("\n")
print(json.dumps(summary))