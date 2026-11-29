from hashlib import file_digest
from io import BytesIO
import json
from pathlib import Path
import sys

base=Path(__file__).resolve().parent
lab=Path(r"O:\BKL046-CALACS-Linux-lab-v1")
source=Path(r"O:\BKL046-NGC2808-F814W-UVIS-v1")
old=Path(r"O:\BKL046-NGC288-drizzle-replay-v1")
sys.path.insert(0,str(lab/"seed-tools"))
import pycdlib

def sha(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()

def mem(iso, body, name, leaf):
    iso.add_fp(BytesIO(body),len(body),iso_path=f"/{name};1",rr_name=leaf)

geo=source/"riscontro-impronte-uvis-f814w.json"
control=json.loads(geo.read_bytes())
frames={r["root"]:dict(r,file=r["leaf"]) for r in control["files"]}
wcs_check=source/"riscontro-allineamento-relativo-uvis.json"
shift_check=source/"riscontro-traslazione-relativa-uvis.json"
inputs=dict(footprintSha256=sha(geo),archivedWcsCheckSha256=sha(wcs_check),
            relativeTranslationCheckSha256=sha(shift_check),frames=frames)
doc=(json.dumps(inputs,indent=2,sort_keys=True)+"\n").encode()
with (base/"inputs.json").open("xb") as f:
    f.write(doc)
iso=pycdlib.PyCdlib()
iso.new(interchange_level=3,vol_ident="CIDATA",rock_ridge="1.09")
mem(iso,b"instance-id: bkl046-uvis-dq256-v1\nlocal-hostname: bkl046-uvis-f814w-mask\n","META.DAT","meta-data")
mem(iso,b"version: 2\nethernets: {}\n","NET.DAT","network-config")
mem(iso,b"#cloud-config\nssh_pwauth: false\nruncmd:\n  - [mkdir, -p, /mnt/uvis-f814w]\n  - [mount, -o, ro, 'LABEL=CIDATA', /mnt/uvis-f814w]\n  - [bash, /mnt/uvis-f814w/run.sh]\n","USER.DAT","user-data")
files=[(base/"run.sh","RUN.SH",None),(base/"replay.py","REPLAY.PY",None),(base/"inputs.json","INPUTS.JSN",None),
       (old/"export/result/runtime.json","RUNTIME.JSN",None), (base/"protocollo.json","PROTOCOL.JSN",None)]
files.extend((source/"flc"/entry["file"],f"F{i}.FIT",entry["sha256"]) for i,entry in enumerate((f for f in frames.values() if f["durationClass"]=="long"),1))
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
