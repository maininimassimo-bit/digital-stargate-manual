"""Exercise the combined-cube comparator on the archived ESO window."""
from hashlib import file_digest
import json
from pathlib import Path
import subprocess
import sys
import tempfile

work,runtime=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
from astropy.io import fits


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


grid=work/"griglia-eso-verificata"
reference=grid/"eso-reference-window.fits"
results={}
with tempfile.TemporaryDirectory(prefix="confronto-",dir=work) as folder:
    tmp=Path(folder)
    for name in ("identity","centrePerturbation","differentWcs","differentHash"):
        path=reference
        if name in {"centrePerturbation","differentWcs"}:
            path=tmp/(name+".fits")
            with fits.open(reference,memmap=False) as copy:
                if name=="centrePerturbation":
                    copy["DATA"].data[5,286:291,222:227]+=7.
                else:
                    copy["DATA"].header["CRPIX1"]+=.01
                copy.writeto(path,checksum=True)
        proof=tmp/(name+".json")
        checksum="0"*64 if name=="differentHash" else digest(path)
        outcome=subprocess.run([sys.executable,"-I","-S","-B",str(work/"confronta-combinazione.py"),
                                str(runtime),str(grid),str(path),checksum,str(proof)],
                               capture_output=True,text=True)
        errors={"differentWcs":"WCS card differs (CRPIX1)","differentHash":"byte digest differs"}
        if name in errors:
            if outcome.returncode==0 or proof.exists() or errors[name] not in outcome.stderr:
                raise ValueError(f"{name} unexpectedly passed: {outcome.stderr}")
            results[name]={"rejected":True}
            continue
        if outcome.returncode:
            raise RuntimeError(outcome.stderr)
        values=json.loads(proof.read_bytes())["contrastByRegionAndSideChannel"]["target25"]["1"]["difference"]
        expected=7 if name=="centrePerturbation" else 0
        if not values["n"] or abs(values["median"]-expected)>.05:
            raise ValueError(f"Incorrect contrast for {name}: {values}")
        results[name]={"commonTargetSpaxels":values["n"],"contrastMedianDelta":values["median"]}
with (work/"collaudo-griglia-eso.json").open("x",encoding="utf-8",newline="\n") as out:
    json.dump({"scope":"archived ESO cutout and synthetic perturbation","cases":results},
               out,sort_keys=True,indent=2)
    out.write("\n")
print(json.dumps(results))