from hashlib import file_digest
from io import BytesIO
import json
from pathlib import Path
import sys

base=Path(__file__).resolve().parent
lab=Path(r"O:\BKL046-CALACS-Linux-lab-v1")
registered=Path(r"O:\BKL046-UVIS-F814W-omega-WCS-FITS-v1")
source=Path(r"O:\BKL046-UVIS-F814W-replica-archivio-v1")
old=Path(r"O:\BKL046-NGC288-drizzle-replay-v1")
sys.path.insert(0,str(lab/"seed-tools"))
import pycdlib

def sha(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()

def mem(iso, body, name, leaf):
    iso.add_fp(BytesIO(body),len(body),iso_path=f"/{name};1",rr_name=leaf)

geo=source/"riscontro-impronte-omega12339.json"
control=json.loads(geo.read_bytes())
frames={r["root"]:dict(r,file=r["leaf"],durationClass="long",seconds=r["metadata"]["EXPTIME"])
        for r in control["frames"] if r["root"] in {"idva07osq","idva07owq"}}
assert len(frames)==2
receipt=registered/"riscontro-serializzazione-wcs.json"
registration=json.loads(receipt.read_bytes())["files"]
for root,row in frames.items():
    assert row["sha256"]==registration[root]["originalSha256"]
    row["originalSha256"]=row["sha256"]
    row["sha256"]=registration[root]["registeredSha256"]
inputs=dict(footprintSha256=sha(geo),serializationSha256=sha(receipt),frames=frames)
doc=(json.dumps(inputs,indent=2,sort_keys=True)+"\n").encode()
with (base/"inputs.json").open("xb") as f:
    f.write(doc)
iso=pycdlib.PyCdlib()
iso.new(interchange_level=3,vol_ident="CIDATA",rock_ridge="1.09")
mem(iso,b"instance-id: bkl046-omega-fpr-wcs-dq256\nlocal-hostname: bkl046-uvis-f814w-mask\n","META.DAT","meta-data")
mem(iso,b"version: 2\nethernets: {}\n","NET.DAT","network-config")
mem(iso,b"#cloud-config\nssh_pwauth: false\nruncmd:\n  - [mkdir, -p, /mnt/uvis-f814w]\n  - [mount, -o, ro, 'LABEL=CIDATA', /mnt/uvis-f814w]\n  - [bash, /mnt/uvis-f814w/run.sh]\n","USER.DAT","user-data")
files=[(base/"run.sh","RUN.SH",None),(base/"replay.py","REPLAY.PY",None),(base/"inputs.json","INPUTS.JSN",None),
       (old/"export/result/runtime.json","RUNTIME.JSN",None), (base/"protocollo.json","PROTOCOL.JSN",None)]
files.extend((registered/"registered"/entry["file"],f"F{i}.FIT",entry["sha256"]) for i,entry in enumerate((f for f in frames.values() if f["durationClass"]=="long"),1))
sums={}
for path,name,pin in files:
    found=sha(path)
    assert pin is None or found==pin
    sums[path.name]=found
    iso.add_file(str(path),iso_path=f"/{name};1",rr_name=path.name)
mem(iso,"".join(f"{d}  /mnt/uvis-f814w/{n}\n" for n,d in sums.items()).encode(),"SHA256.SUM","sha256sums")
seed=base/"uvis-mask-seed.iso"
with seed.open("xb") as f:
    iso.write_fp(f)
iso.close()
with (base/"uvis-mask-result.raw").open("xb") as f:
    f.truncate(1024**3)
report=dict(isoSha256=sha(seed),isoBytes=seed.stat().st_size,seedMemberSha256=sums,
            parentQcowSha256=sha(old/"drizzle-offline.qcow2"),nativePixInsight=False)
with (base/"avvio.json").open("x",encoding="utf-8",newline="\n") as f:
    json.dump(report,f,indent=2,sort_keys=True)
    f.write("\n")
print(report["isoSha256"],report["parentQcowSha256"])
