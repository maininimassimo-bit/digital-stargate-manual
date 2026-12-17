from hashlib import file_digest,sha256
from io import BytesIO
from pathlib import Path
import json
import sys

base=Path(__file__).resolve().parent
lab=Path(r"O:\BKL046-CALACS-Linux-lab-v1")
sys.path.insert(0,r"O:\BKL046-ACS-WFC-runtime-7.2.0")
sys.path.insert(0,str(lab/"seed-tools"))
from astropy.io import fits
import pycdlib


def put_text(iso,short,name,text):
    data=text.encode("ascii")
    iso.add_fp(BytesIO(data),len(data),iso_path=f"/{short};1",rr_name=name)


def primary_variant(path,digest):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=digest:
        raise ValueError("Archived RAW SHA256 mismatch")
    with fits.open(BytesIO(data)) as h:
        header=h[0].header
        boundary=h[0].fileinfo()["datLoc"]
        places=[i for i in range(0,boundary,80) if data[i:i+8]==b"PCTECORR"]
        if len(places)!=1 or header["PCTECORR"]!="PERFORM" or "CHECKSUM" in header:
            raise ValueError("Unexpected PCTECORR or header checksum")
        card=str(fits.Card("PCTECORR","OMIT",header.comments["PCTECORR"])).encode("ascii")
        offset=places[0]
        modified=data[:offset]+card+data[offset+80:]
        check=header.copy()
        check["PCTECORR"]="OMIT"
        with fits.open(BytesIO(modified)) as v:
            v.verify("exception")
            if check!=v[0].header or len(data)!=len(modified) or data[boundary:]!=modified[boundary:]:
                raise ValueError("Additional input differences")
    return modified,offset


def main():
    iso=pycdlib.PyCdlib()
    iso.new(interchange_level=3,vol_ident="CIDATA",rock_ridge="1.09")
    sums=[]
    def add(path,short,relative,known=None):
        with path.open("rb") as stream:
            digest=file_digest(stream,"sha256").hexdigest()
        if known is not None and known!=digest:
            raise ValueError(path)
        iso.add_file(str(path),iso_path=f"/{short};1",rr_name=relative.rsplit("/",1)[-1])
        sums.append(f"{digest}  /mnt/acs10775/{relative}\n")
    put_text(iso,"META.DAT","meta-data","instance-id: bkl046-calacs-acs10775-flt-01\nlocal-hostname: bkl046-calacs-acs10775\n")
    put_text(iso,"NET.DAT","network-config","version: 2\nethernets: {}\n")
    put_text(iso,"USER.DAT","user-data","#cloud-config\nssh_pwauth: false\nruncmd:\n  - [mkdir, -p, /mnt/acs10775]\n  - [mount, -o, ro, 'LABEL=CIDATA', /mnt/acs10775]\n  - [bash, /mnt/acs10775/run-flt.sh]\n")
    add(base/"run-flt.sh","RUN.SH","run-flt.sh")
    add(lab/"mamba-unpacked/bin/micromamba","MAMBA.BIN","micromamba")
    for short,name in (("CONDA","conda"),("INPUTS","inputs"),("REFS","references")):
        iso.add_directory(iso_path=f"/{short}",rr_name=name)
    entries=json.loads((lab/"conda-linux-lock.json").read_bytes())
    explicit=["@EXPLICIT\n"]
    for i,p in enumerate(entries):
        add(lab/"conda-offline"/p["name"],f"CONDA/P{i:03d}.PKG",f"conda/{p['name']}",p["sha256"])
        explicit.append(f"file:///mnt/acs10775/conda/{p['name']}#{p['md5']}\n")
    put_text(iso,"EXPLICIT.TXT","explicit.txt","".join(explicit))
    inputs=json.loads((base/"manifest-acquisizione.json").read_bytes())
    variants=[]
    for i,(name,p) in enumerate(sorted(inputs["files"].items())):
        if name.endswith("_flt.fits"):
            continue
        if name.endswith("_raw.fits"):
            data,offset=primary_variant(base/"raw"/name,p["sha256"])
            dest=base/"inputs"/name
            dest.parent.mkdir(exist_ok=True)
            with dest.open("xb") as f:
                f.write(data)
            digest=sha256(data).hexdigest()
            variants.append(dict(file=name,root=name.split("_")[0],originalSha256=p["sha256"],sha256=digest,
                                 cardOffset=offset,changedKeyword="PCTECORR",oldValue="PERFORM",newValue="OMIT"))
            add(dest,f"INPUTS/R{i:02d}.FIT",f"inputs/{name}",digest)
        else:
            add(base/"references"/name,f"REFS/R{i:02d}.FIT",f"references/{name}",p["sha256"])
    if len(variants)!=6 or {v["root"] for v in variants}!=set(inputs["exposures"]):
        raise ValueError("The seed must contain the six planned exposures")
    (base/"varianti.json").write_text(json.dumps(variants,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    put_text(iso,"SHA256.SUM","sha256sums","".join(sums))
    iso.write(str(base/"acs10775-flt-seed.iso"))
    iso.close()
    print(f"ISO verified sources {len(sums)}")


if __name__=="__main__":
    main()