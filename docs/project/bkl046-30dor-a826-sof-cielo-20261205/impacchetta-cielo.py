"""Build the immutable-input archive and guest seed for the complete sky recipe."""
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import sys
import tarfile

root,manifest,wheel,guest,destination=map(Path,sys.argv[1:])
report=json.loads(manifest.read_bytes())
records=report["inputOrder"]
if not (report["allInputsVerified"] and report["allScibasicStagesCompleted"]
        and not report["missingIfus"] and report["verifiedIfus"]==24
        and report["recipe"]=="muse_create_sky" and report["recipeArgs"]==[]
        and len(records)==29 and sum(r["role"]=="PIXTABLE_SKY" for r in records)==24):
    raise ValueError("The complete sky input manifest has not been verified")
if sha256(wheel.read_bytes()).hexdigest()!="a905827335f0066af3fd416c5cf9b1f29dffaf4d0914b714555213d1809f38d4":
    raise ValueError("Unexpected ISO library")
sys.path.insert(0,str(wheel))
from pycdlib import PyCdlib

validated=[]
leaves=set()
root=root.resolve()
for entry in records:
    name=entry["name"]
    if re.fullmatch(r"[A-Za-z0-9._-]+\.fits",name) is None or name in leaves:
        raise ValueError(f"Unexpected input file name: {name}")
    leaves.add(name)
    if re.fullmatch(r"[A-Z_]+",entry["role"]) is None:
        raise ValueError("Unexpected ESO role")
    path=(root/entry["archivePath"]).resolve(strict=True)
    if not path.is_relative_to(root) or path.stat().st_size!=entry["bytes"]:
        raise ValueError(f"Invalid source path or size: {path}")
    validated.append((entry,path))

class HashReader:
    def __init__(self,file):
        self.file=file
        self.sha=sha256()
    def read(self,n):
        result=self.file.read(n)
        self.sha.update(result)
        return result

class HashWriter:
    def __init__(self,file):
        self.file=file
        self.sha=sha256()
    def write(self,data):
        n=self.file.write(data)
        if n!=len(data):
            raise OSError("Short write while archiving")
        self.sha.update(data)
        return n

destination.mkdir()
with (destination/"ingressi.tar").open("xb") as file:
    writer=HashWriter(file)
    with tarfile.open(fileobj=writer,mode="w|",format=tarfile.USTAR_FORMAT,
                      bufsize=4*1024*1024,copybufsize=4*1024*1024) as archive:
        for record,path in validated:
            item=tarfile.TarInfo(record["name"])
            item.size=record["bytes"]
            with path.open("rb") as source:
                reader=HashReader(source)
                archive.addfile(item,reader)
                if source.read(1) or reader.sha.hexdigest()!=record["sha256"]:
                    raise ValueError(f"Source differs from manifest: {path}")
    size=file.tell()
    digest=writer.sha.hexdigest()

user="#cloud-config\nruncmd:\n  - [bash, /usr/local/bin/dsg-sky]\nwrite_files:\n  - path: /usr/local/bin/dsg-sky\n    permissions: '0755'\n    content: |\n"
user+="".join("      "+line+"\n" for line in guest.read_text().splitlines())
payload={
    "user-data":user.encode(),
    "meta-data":b"instance-id: dsg-a826-sky-01\nlocal-hostname: dsg-a826-sky\n",
    "stage.sof":"".join(f"/mnt/dsg-sky/input/{r['name']} {r['role']}\n" for r in records).encode(),
    "SHA256SUMS":"".join(f"{r['sha256']}  {r['name']}\n" for r in records).encode(),
    "input-bytes.txt":f"{size}\n".encode(),
}
image=PyCdlib()
image.new(vol_ident="CIDATA",rock_ridge="1.09",interchange_level=3)
for index,(name,value) in enumerate(payload.items()):
    image.add_fp(io.BytesIO(value),len(value),f"/FILE{index};1",rr_name=name)
image.write(str(destination/"seed.iso"))
image.close()
out=dict(inputTarBytes=size,inputTarSha256=digest,seedSha256=sha256((destination/"seed.iso").read_bytes()).hexdigest(),
         manifestSha256=sha256(manifest.read_bytes()).hexdigest(),inputCount=len(records))
with (destination/"consegna.json").open("x",encoding="utf-8") as file:
    json.dump(out,file,indent=2,sort_keys=True)
print(json.dumps(out,sort_keys=True))
