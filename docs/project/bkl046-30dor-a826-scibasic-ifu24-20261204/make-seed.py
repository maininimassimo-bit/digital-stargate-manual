import hashlib,io,sys
from pathlib import Path
root,work=map(Path,sys.argv[1:])
wheel=root/"pycdlib-1.14.0-py2.py3-none-any.whl"
if hashlib.sha256(wheel.read_bytes()).hexdigest()!="a905827335f0066af3fd416c5cf9b1f29dffaf4d0914b714555213d1809f38d4":
    raise ValueError("wheel differs")
sys.path.insert(0,str(wheel))
from pycdlib import PyCdlib
guest=(work/"guest.sh").read_text()
user="#cloud-config\nruncmd:\n  - [bash, /usr/local/bin/dsg-scibasic]\nwrite_files:\n  - path: /usr/local/bin/dsg-scibasic\n    permissions: '0755'\n    content: |\n"
user+="".join("      "+line+"\n" for line in guest.splitlines())
data={"user-data":user.encode(),"meta-data":b"instance-id: dsg-a826-scibasic-01\nlocal-hostname: dsg-a826-scibasic\n"}
paths=sorted(work.glob("*.fits*"))+[work/"SHA256SUMS",work/"stage.sof"]
iso=PyCdlib()
iso.new(vol_ident="CIDATA",rock_ridge="1.09",interchange_level=3)
for index, (name, payload) in enumerate(data.items()):
    iso.add_fp(io.BytesIO(payload),len(payload),f"/META{index};1",rr_name=name)
for index, file in enumerate(paths):
    iso.add_file(str(file),f"/INPUT{index};1",rr_name=file.name)
iso.write(str(work/"seed.iso"))
iso.close()
with (work/"seed.iso").open("rb") as f:
    print(hashlib.file_digest(f,"sha256").hexdigest())