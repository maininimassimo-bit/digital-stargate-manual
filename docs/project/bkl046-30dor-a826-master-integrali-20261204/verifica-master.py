"""Verify the exact identity, byte length, hash, and FITS structure of both A826 masters."""
from hashlib import file_digest,sha256
import json
from pathlib import Path
import sys

root, work, runtime, output = map(Path,sys.argv[1:5])
categories = sys.argv[5:]
sys.path.insert(0,str(runtime))
from astropy.io import fits

previous=root/"BKL046-30Dor-A826-tabelle-effettive-ESO-20261204"
pin="b049e64409a36bcbed5cdf27ad536b4b9d192d96066aa06354eaa02abc820499"
ledger=(previous/"riscontro-calibrazioni.json").read_bytes()
if sha256(ledger).hexdigest()!=pin:
    raise ValueError("Pinned prior calibration manifest differs")
targets=[r for r in json.loads(ledger)["candidateFiles"] if not r["fullArtifact"]]
if set(categories)-{r["category"] for r in targets} or not categories:
    raise ValueError("Unexpected calibration selector")
expected_names={f"CHAN{n:02}.{dtype}" for n in range(1,25) for dtype in ("DATA","DQ","STAT")}
records=[]
for target in targets:
    category=target["category"]
    if category not in categories:
        continue
    path=work/(Path(target["archivedFile"]).stem+".fits")
    prefix=(previous/target["archivedFile"]).read_bytes()
    if sha256(prefix).hexdigest()!=target["sha256"] or path.stat().st_size!=target["availableArchiveBytes"]:
        raise ValueError("Wrong pinned length or prefix digest")
    with path.open("rb") as f:
        if f.read(len(prefix))!=prefix:
            raise ValueError("Exact pinned header prefix differs")
        f.seek(0)
        digest=file_digest(f,"sha256").hexdigest()
    with fits.open(path,memmap=True) as hdus:
        geometry=[(h.name,list(h.shape)) for h in hdus[1:]]
        header=hdus[0].header
        if header["ORIGFILE"]!=target["originalName"] or header["ESO PRO CATG"]!=category:
            raise ValueError("Unexpected archive calibration role or name")
        if len(geometry)!=72 or {name for name,_ in geometry}!=expected_names or any(shape!=[4112,4096] for _,shape in geometry):
            raise ValueError("Detector extension schema differs")
    r=dict(archiveId=target["archiveID"],originalName=target["originalName"],category=category,
           bytes=path.stat().st_size,sha256=digest,prefixSha256=target["sha256"],fitsExtensions=geometry)
    recovered=work/f"{category}-ripresa.json"
    if recovered.exists() and json.loads(recovered.read_text())["sha256"]!=digest:
        raise ValueError("Previously verified assembly digest differs")
    records.append(r)
report=dict(schema="BKL046_A826_COMPLETE_MASTER_FITS_VERIFICATION_V1",
            previousCalibrationManifestSha256=pin,records=records,historicalPixelTablesRecovered=False)
with output.open("x",encoding="utf-8",newline="\n") as f:
    print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False),file=f)
