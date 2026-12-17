from pathlib import Path
from io import BytesIO
import hashlib
import json
import sys

base = Path.cwd()
sys.path.insert(0, str(base / "seed-tools"))
import pycdlib

raw = Path(r"O:\BKL046-NGC288-RAW-riferimenti-v1")
seed = Path(r"O:\BKL046-NGC288-CALACS-preflight-v1")
refs = json.loads((raw / "manifest.json").read_bytes())["files"]
stage = json.loads((seed / "preflight.json").read_bytes())
iso = pycdlib.PyCdlib()
iso.new(interchange_level=3, vol_ident="CIDATA", rock_ridge="1.09")

def mem(name, short, text):
    blob = text.encode("ascii")
    iso.add_fp(BytesIO(blob), len(blob), iso_path=f"/{short};1", rr_name=name)

def directory(short, name):
    iso.add_directory(iso_path=short, rr_name=name)

def add(path, short, name):
    iso.add_file(str(path), iso_path=f"{short};1", rr_name=name)

def line(digest, name):
    return f"{digest}  /mnt/ngc288/{name}\n"

mem("meta-data", "META.DAT", "instance-id: bkl046-calacs-02\nlocal-hostname: bkl046-calacs\n")
mem("user-data", "USER.DAT", "#cloud-config\nssh_pwauth: false\nruncmd:\n  - [mkdir, -p, /mnt/ngc288]\n  - [mount, -o, ro, 'LABEL=CIDATA', /mnt/ngc288]\n  - [bash, /mnt/ngc288/run-calacs.sh]\n")
add(base/"run-calacs-v2.sh", "/RUN.SH", "run-calacs.sh")
p = base/"mamba-unpacked/bin/micromamba"
add(p, "/MAMBA.TBZ", "micromamba")
sums = [line(hashlib.sha256(p.read_bytes()).hexdigest(), "micromamba")]
directory("/REFS", "references")
directory("/INPUTS", "inputs")
for n,(name, rec) in enumerate(sorted(refs.items())):
    if name.endswith("_raw.fits"):
        continue
    add(raw/name, f"/REFS/R{n:03d}.FIT", name)
    sums.append(line(rec["sha256"], f"references/{name}"))
roots = sorted({v["root"] for v in stage["variants"]})
for n, root in enumerate(roots):
    prefix = f"/INPUTS/ROOT{n}"
    directory(prefix, root)
    for m,v in enumerate(v for v in stage["variants"] if v["root"]==root):
        variant=prefix+f"/VAR{m}"
        directory(variant,v["variant"])
        p=seed/v["file"]
        add(p,variant+"/RAW.FIT",p.name)
        sums.append(line(v["sha256"], "inputs/"+v["file"]))
mem("sha256sums", "SHA256.SUM", "".join(sums))
iso.write(str(base/"ngc288-seed-v2.iso"))
iso.close()