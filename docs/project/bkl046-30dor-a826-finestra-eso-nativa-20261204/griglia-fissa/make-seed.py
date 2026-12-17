import hashlib,io,sys
from pathlib import Path
root,work=map(Path,sys.argv[1:])
wheel=root/"pycdlib-1.14.0-py2.py3-none-any.whl"
if hashlib.sha256(wheel.read_bytes()).hexdigest()!="a905827335f0066af3fd416c5cf9b1f29dffaf4d0914b714555213d1809f38d4": raise ValueError("wheel differs")
sys.path.insert(0,str(wheel))
from pycdlib import PyCdlib
guest=(work/"guest.sh").read_text()
user="#cloud-config\nruncmd:\n  - [bash, /usr/local/bin/dsg-window-test]\nwrite_files:\n  - path: /usr/local/bin/dsg-window-test\n    permissions: '0755'\n    content: |\n"
user+="".join("      "+line+"\n" for line in guest.splitlines())
data={n:(work/n).read_bytes() for n in ("reference.fits","kernel.fits","complete.fits","unpadded.fits","wcs.fits")}
checks="".join(hashlib.sha256(raw).hexdigest()+"  "+n+"\n" for n,raw in data.items())
(work/"SHA256SUMS").write_bytes(checks.encode())
data.update({"user-data":user.encode(),"meta-data":b"instance-id: dsg-a826-window-03\nlocal-hostname: dsg-a826-window\n","SHA256SUMS":checks.encode()})
iso=PyCdlib()
iso.new(vol_ident="CIDATA",rock_ridge="1.09",interchange_level=3)
for dest,contents in data.items():
    iso.add_fp(io.BytesIO(contents),len(contents),f"/{dest.upper().replace('-','_')};1",rr_name=dest)
iso.write(str(work/"seed.iso"))
iso.close()
print(hashlib.sha256((work/"seed.iso").read_bytes()).hexdigest())
