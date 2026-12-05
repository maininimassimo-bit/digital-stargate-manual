"""Build and read back an offline DrizzlePac seed for association j9l929010."""
from hashlib import file_digest,sha256
from io import BytesIO
import json
from pathlib import Path
import sys

BASE = Path(__file__).parent
HISTORIC = Path(r"O:\BKL046-NGC288-drizzle-replay-v1")
LAB = Path(r"O:\BKL046-CALACS-Linux-lab-v1")


def checksum(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def locked(path, pin):
    if checksum(path) != pin:
        raise ValueError(f"Pin differs: {path.name}")
    return path


class DigestSink:
    def __init__(self):
        self.hash = sha256()
        self.size = 0

    def write(self, data):
        self.hash.update(data)
        self.size += len(data)
        return len(data)


def main():
    sys.path.insert(0,str(LAB/"seed-tools"))
    import pycdlib
    partial = BASE/"ngc288-j9l929010-seed.iso.partial"
    final = BASE/"ngc288-j9l929010-seed.iso"
    receipt = BASE/"seed-riscontro.json"
    if any(path.exists() for path in (final,receipt)):
        raise FileExistsError("Seed already exists")
    iso = pycdlib.PyCdlib()
    iso.new(interchange_level=3,vol_ident="CIDATA",rock_ridge="1.09")
    members = {}

    def add_memory(short,name,body):
        absolute="/"+name
        content=body.encode("ascii")
        iso.add_fp(BytesIO(content),len(content),iso_path=f"/{short};1",rr_name=name)
        members[absolute]=(len(content),sha256(content).hexdigest())

    def add_file(path,short,name,pin=None):
        observed=checksum(path)
        if pin is not None and observed!=pin:
            raise ValueError(f"Input differs: {path.name}")
        iso.add_file(str(path),iso_path=f"/{short};1",rr_name=name.rsplit("/",1)[-1])
        members["/"+name]=(path.stat().st_size,observed)

    add_memory("META.DAT","meta-data","instance-id: bkl046-ngc288-j9l929010-v1\nlocal-hostname: bkl046-drizzle\n")
    add_memory("NET.DAT","network-config","version: 2\nethernets: {}\n")
    add_memory("USER.DAT","user-data","#cloud-config\nssh_pwauth: false\nruncmd:\n"
               "  - [mkdir, -p, /mnt/ngc288]\n  - [mount, -o, ro, 'LABEL=CIDATA', /mnt/ngc288]\n"
               "  - [bash, /mnt/ngc288/run-drizzle.sh]\n")
    add_file(BASE/"run-drizzle.sh","RUN.SH","run-drizzle.sh")
    add_file(LAB/"mamba-unpacked/bin/micromamba","MAMBA.BIN","micromamba",
             "701f39c06f8e6a670a0e186c8479b9e5c0502a2f0cda6cef65d83bdd2875e8bd")
    for short,name in (("CONDA","conda"),("INPUTS","inputs"),("CONFIG","config"),("WHEELS","wheelhouse")):
        iso.add_directory(iso_path=f"/{short}",rr_name=name)
    conda = json.loads(locked(HISTORIC/"python-conda-lock.json",
        "9a1df6f32d5d64dd889b8eacbb9ccd47c3e5eac5a448f8c50daccbc06a8c7c0d").read_bytes())
    wheels = json.loads(locked(HISTORIC/"wheelhouse.json",
        "86f0322831a674129a8790f546048a187b10c69a6686ed881287e2840a151380").read_bytes())
    explicit=["@EXPLICIT\n"]
    for i,item in enumerate(conda):
        leaf=item["name"]
        add_file(HISTORIC/"python-conda"/leaf,f"CONDA/P{i:03d}.PKG",f"conda/{leaf}",item["sha256"])
        explicit.append(f"file:///mnt/ngc288/conda/{leaf}#{item['md5']}\n")
    add_memory("EXPLICIT.TXT","explicit.txt","".join(explicit))
    for i,item in enumerate(wheels):
        leaf=item["file"]
        add_file(HISTORIC/"wheelhouse"/leaf,f"WHEELS/W{i:03d}.WHL",f"wheelhouse/{leaf}",item["sha256"])
    config=BASE/"config"
    for i,name in enumerate(("parametri.json","associazioni.json","posizioni.json","pins.json","37g1550cj_mdz.fits")):
        add_file(config/name,f"CONFIG/C{i:03d}.DAT",f"config/{name}")
    add_file(BASE/"replay.py","CONFIG/REPLAY.PY","config/replay.py")
    add_file(HISTORIC/"requirements-linux.txt","CONFIG/REQ.TXT","config/requirements-linux.txt",
             "71d7fd4607f01d07dee51edd9ee0ae2575e3d5a348aa5ca534335537712af113")
    files=json.loads((config/"associazioni.json").read_bytes())
    if len(files)!=5 or len({row["name"] for row in files})!=5:
        raise ValueError("Unexpected FLC count")
    for i,item in enumerate(files):
        name=item["name"]
        add_file(BASE/"flc"/name,f"INPUTS/F{i:03d}.FIT",f"inputs/{name}",item["sha256"])
    hashes = "".join(f"{digest}  /mnt/ngc288{name}\n" for name,(_,digest) in members.items())
    add_memory("SHA256.SUM","sha256sums",hashes)
    if not partial.exists():
        iso.write(str(partial))
    iso.close()
    reread = pycdlib.PyCdlib()
    reread.open(str(partial))
    try:
        for name,expected in members.items():
            sink=DigestSink()
            reread.get_file_from_iso_fp(sink,rr_path=name)
            if (sink.size,sink.hash.hexdigest())!=expected:
                raise ValueError(f"Seed readback differs: {name}")
    finally:
        reread.close()
    report={"schema":"BKL046_NGC288_THIRD_SHORT_OFFLINE_SEED_V1","isoBytes":partial.stat().st_size,
            "isoSha256":checksum(partial),"memberCount":len(members),"flcCount":len(files),
            "condaCount":len(conda),"wheelCount":len(wheels),"readbackAll":True,"executed":False}
    partial.rename(final)
    with receipt.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report,out,indent=2,sort_keys=True,allow_nan=False)
        out.write("\n")
    print(json.dumps(report),flush=True)


if __name__=="__main__":
    main()
