"""Freeze the four SOFs, static checks and worker count in a guest seed."""
import hashlib,io,json,sys
from pathlib import Path
base,work,archive=map(Path,sys.argv[1:4])
workers=int(sys.argv[4])
if workers not in (1,2):
    raise ValueError("Invalid worker count")
verified=json.loads((archive/"riscontro.json").read_bytes())
static=json.loads((archive/"ingressi-statici.json").read_bytes())
bundle=archive/"sof-senza-modello"
decision=json.loads((bundle/"materializzazione.json").read_bytes())
if not (decision["mode"]=="WITHOUT_SKY_CANDIDATE_BASE_CALIBRATION_ONLY"
        and decision["independenceOrModelSha256"]=="3b80084e2cc3d572b523e7a2e454667657377771193143eb2b47649b5025bc1a"
        and len(decision["exposures"])==4
        and verified["tarSha256"]==static["tarSha256"] and verified["tarBytes"]==static["tarBytes"]):
    raise ValueError("Missing or altered input proof")
if (archive/"ingressi-statici.tar").stat().st_size!=verified["tarBytes"]:
    raise ValueError("Changed static archive")
wheel=base/"pycdlib-1.14.0-py2.py3-none-any.whl"
if hashlib.sha256(wheel.read_bytes()).hexdigest()!="a905827335f0066af3fd416c5cf9b1f29dffaf4d0914b714555213d1809f38d4":
    raise ValueError("ISO dependency hash differs")
sys.path.insert(0,str(wheel))
from pycdlib import PyCdlib

guest=(work/"guest.sh").read_text()
user="#cloud-config\nruncmd:\n  - [bash, /usr/local/bin/dsg-science-base]\nwrite_files:\n  - path: /usr/local/bin/dsg-science-base\n    permissions: '0755'\n    content: |\n"
user+="".join("      "+line+"\n" for line in guest.splitlines())
data={
    "user-data":user.encode(),
    "meta-data":b"instance-id: dsg-a826-science-base-01\nlocal-hostname: dsg-a826-science-base\n",
    "input-bytes.txt":f"{verified['tarBytes']}\n".encode(),
    "worker-count.txt":f"{workers}\n".encode(),
    "SHA256SUMS":"".join(f"{r['source']['sha256']}  {r['name']}\n" for r in static["assets"].values()).encode(),
}
for i in range(1,5):
    name=f"exposure-{i:02d}.sof"
    text=(bundle/name).read_text()
    if len(text.splitlines())!=14 or any(line.endswith((" SKY_LINES"," SKY_CONTINUUM")) for line in text.splitlines()):
        raise ValueError(f"Unexpected science SOF: {name}")
    data[name]=text.encode()
iso=PyCdlib()
iso.new(vol_ident="CIDATA",rock_ridge="1.09",interchange_level=3)
for index,(name,value) in enumerate(data.items()):
    iso.add_fp(io.BytesIO(value),len(value),f"/FILE{index};1",rr_name=name)
iso.write(str(work/"seed.iso"))
iso.close()
print(hashlib.sha256((work/"seed.iso").read_bytes()).hexdigest())