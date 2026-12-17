"""Check the pose 2 ARCFILE/DATE-OBS distinction on real and altered headers."""
import json
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import tempfile

root,work,runtime=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
from astropy.io import fits

science=root/"BKL046-30Dor-A826-scibasic-quattro-pose-20261205"
branch=science/"ingressi-statici.json"
archive=science/"base-scientifica/posa-02"
raw="MUSE.2014-08-19T09:21:26.136"
date_obs="2014-08-19T09:21:26.135"
seen=[]
for ifu in range(1,21):
    leaf=archive/f"IFU-{ifu:02}"/f"PIXTABLE_OBJECT_0001-{ifu:02}.fits"
    header=fits.getheader(leaf)
    if (header["ARCFILE"],header["DATE-OBS"],header["EXTNAME"])!=(raw+".fits",date_obs,f"CHAN{ifu:02}"):
        raise ValueError(f"{leaf.name}: unexpected archived exposure")
    seen.append(ifu)
proof=json.loads((work/"riscontro-data-osservazione-posa02.json").read_bytes())
if proof["sample"]["dateObs"]!=date_obs or proof["sample"]["arcfile"]!=raw+".fits":
    raise ValueError("Full sample digest is not associated with the raw header")

with tempfile.TemporaryDirectory(prefix="A826-date-negative-",dir=work) as directory:
    tmp=Path(directory)
    source=tmp/"wrong-date.fits"
    original=fits.getheader(archive/"IFU-01/PIXTABLE_OBJECT_0001-01.fits")
    original["DATE-OBS"]=raw.removeprefix("MUSE.")
    fits.PrimaryHDU(header=original).writeto(source,output_verify="silentfix")
    target=tmp/"report.json"
    proc=subprocess.run([sys.executable,"-I","-S","-B",str(work/"lega-prodotti.py"),
                         str(runtime),str(target),"sample",str(source),raw,"01",
                         sha256(source.read_bytes()).hexdigest(),"--branches",str(branch)],
                        capture_output=True,text=True)
    if proc.returncode==0 or target.exists() or "pixel table observation differs" not in proc.stderr:
        raise ValueError(f"Incorrect observation time accepted: {proc.stderr}")
report={"raw":raw,"rawDateObs":date_obs,"archivedIfuHeaders":seen,
        "fullSampleSha256":proof["sample"]["sha256"],"wrongDateRejected":True,
        "skyModelUsed":False}
with (work/"collaudo-data-osservazione-posa02.json").open("x",encoding="utf-8",newline="\n") as out:
    json.dump(report,out,sort_keys=True,indent=2)
    out.write("\n")
print(json.dumps(report))