"""Build the read-only pilot from pinned, real A826 pixel tables and calibrations."""
from hashlib import file_digest,sha256
import io
import json
from pathlib import Path
import sys

root,work,manifest,wheel=map(Path,sys.argv[1:])
report=json.loads(manifest.read_bytes())
records=[
    rec for rec in report["inputOrder"]
    if rec["role"]!="PIXTABLE_SKY" or rec["name"] in ("PIXTABLE_SKY_0001-23.fits","PIXTABLE_SKY_0001-24.fits")
]
if [r["name"] for r in records if r["role"]=="PIXTABLE_SKY"]!=[
    "PIXTABLE_SKY_0001-23.fits","PIXTABLE_SKY_0001-24.fits"
] or len(records)!=7 or report["recipe"]!="muse_create_sky":
    raise ValueError("Unexpected pilot inputs")
for r in records:
    file=root/r["archivePath"]
    with file.open("rb") as f:
        if file_digest(f,"sha256").hexdigest()!=r["sha256"] or f.tell()!=r["bytes"]:
            raise ValueError(f"Different input {file}")
if sha256(wheel.read_bytes()).hexdigest()!="a905827335f0066af3fd416c5cf9b1f29dffaf4d0914b714555213d1809f38d4":
    raise ValueError("Unexpected ISO library")
sys.path.insert(0,str(wheel))
from pycdlib import PyCdlib

guest=(work/"guest.sh").read_text()
user="#cloud-config\nruncmd:\n  - [bash, /usr/local/bin/dsg-sky-pilot]\nwrite_files:\n  - path: /usr/local/bin/dsg-sky-pilot\n    permissions: '0755'\n    content: |\n"
user+="".join("      "+line+"\n" for line in guest.splitlines())
data={
    "user-data":user.encode(),
    "meta-data":b"instance-id: dsg-a826-sky-pilot-01\nlocal-hostname: dsg-a826-sky-pilot\n",
    "stage.sof":"".join(f"/mnt/dsg-sky-pilot/{r['name']} {r['role']}\n" for r in records).encode(),
    "SHA256SUMS":"".join(f"{r['sha256']}  {r['name']}\n" for r in records).encode(),
}
image=PyCdlib()
image.new(vol_ident="CIDATA",rock_ridge="1.09",interchange_level=3)
for index,(name,value) in enumerate(data.items()):
    image.add_fp(io.BytesIO(value),len(value),f"/FILE{index};1",rr_name=name)
for index,r in enumerate(records):
    image.add_file(str(root/r["archivePath"]),f"/INPUT{index};1",rr_name=r["name"])
image.write(str(work/"seed.iso"))
image.close()
with (work/"seed.iso").open("rb") as f:
    seed_digest=file_digest(f,"sha256").hexdigest()
result=dict(scope="Pilot limited to real IFUs 23 and 24",
            expectedWavelengthAngstrom=[6535,6605],sourceManifestSha256=sha256(manifest.read_bytes()).hexdigest(),
            seedSha256=seed_digest,fullSkyExposure=False,runtimeFallbackMustBeObserved=True,
            inputOrder=records)
with (work/"input-pins.json").open("x",encoding="utf-8") as file:
    json.dump(result,file,indent=2,sort_keys=True)
print(seed_digest)