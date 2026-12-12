"""Archive complete IFU slots and compare the repeat against the isolated pilot."""
from hashlib import file_digest,sha256
import io
import json
from pathlib import Path
import re
import shutil
import sys
import tarfile
import tempfile

serial, disk, runtime, archive, pilot=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
import numpy as np
from astropy.io.fits import open as open_fits

stride=768*1024*1024
records={}
for line in serial.read_text(encoding="utf-8").splitlines():
    match=re.fullmatch(r"DSG_IFU_READY (\d{2}) (\d+) ([0-9a-f]{64}) (\d+)",line)
    if match is None:
        continue
    ifu,sz,digest,rss=match.groups()
    if ifu in records or not (1<=int(ifu)<=24 and 0<int(sz)<stride and int(rss)>0):
        raise ValueError(f"Invalid slot declaration: {line}")
    records[ifu]={"tarBytes":int(sz),"tarSha256":digest,"peakSampledRssKiB":int(rss)}

class Slot(io.RawIOBase):
    def __init__(self,file,offset,length):
        self.file=file
        self.offset=offset
        self.length=length
        self.where=0
    def tell(self):
        return self.where
    def read(self,size=-1):
        size=self.length-self.where if size<0 else min(size,self.length-self.where)
        self.file.seek(self.offset+self.where)
        contents=self.file.read(size)
        if len(contents)!=size:
            raise EOFError("Guest slot truncated")
        self.where+=size
        return contents
    def seek(self,offset,whence=0):
        base=(0,self.where,self.length)[whence]
        new=base+offset
        if new<0 or new>self.length:
            raise ValueError("Guest slot position outside result")
        self.where=new
        return new

def read_digest(file):
    with file.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()

def extract_ifu(ifu,record,folder,file):
    slot=Slot(file,stride*(int(ifu)-1),record["tarBytes"])
    digest=sha256()
    for chunk in iter(lambda:slot.read(4*1024*1024),b""):
        digest.update(chunk)
    if digest.hexdigest()!=record["tarSha256"]:
        raise ValueError(f"Transfer differs for IFU {ifu}")
    slot.seek(0)
    names=(f"PIXTABLE_SKY_0001-{ifu}.fits",f"SKY_RED_0001-{ifu}.fits")
    expected=set(names)|{"products.sha256","execution.log","rss-samples-kib.txt","exit-code.txt"}
    with tarfile.open(fileobj=slot,mode="r:") as tar:
        children=tar.getmembers()
        if len(children)!=len(expected) or {e.name for e in children}!=expected or any(
            not e.isfile() or e.size<=0 or e.offset_data+e.size>slot.length for e in children
        ):
            raise ValueError(f"Invalid members in IFU {ifu}")
        for e in children:
            with tar.extractfile(e) as payload, (folder/e.name).open("xb") as out:
                shutil.copyfileobj(payload,out,1024*1024)
    if (folder/"exit-code.txt").read_text().strip()!="0":
        raise ValueError(f"Nonzero exit for IFU {ifu}")
    ran=(folder/"execution.log").read_text()
    m=re.findall(r"Recipe operation\(s\) took\s+([\d.eE+-]+) seconds",ran)
    if len(m)!=1:
        raise ValueError(f"No unique elapsed time for IFU {ifu}")
    declared=[]
    for line in (folder/"products.sha256").read_text().splitlines():
        digest,name=line.split("  ",1)
        if name not in names or read_digest(folder/name)!=digest:
            raise ValueError(f"Digest mismatch for IFU {ifu}")
        declared.append(name)
    if tuple(declared)!=names:
        raise ValueError(f"Missing product for IFU {ifu}")
    with open_fits(folder/names[0],memmap=True) as hdus:
        hdus.verify("exception")
        fields=("xpos","ypos","lambda","data","stat","dq","origin")
        shapes={hdus[key].shape for key in fields}
        if len(shapes)!=1 or hdus[0].name!=f"CHAN{ifu}":
            raise ValueError(f"Pixel table geometry differs for IFU {ifu}")
        rows=hdus["data"].data.size
        good=np.isfinite(hdus["lambda"].data)&np.isfinite(hdus["data"].data)&np.isfinite(hdus["stat"].data)&(hdus["stat"].data>=0)
        if rows<=0 or not good.any():
            raise ValueError(f"No calibrated rows for IFU {ifu}")
        record.update(rows=rows,finiteNonnegativeRows=int(good.sum()),seconds=float(m[0]),
                      products={name:read_digest(folder/name) for name in names})
        record["dqNonzeroRows"]=int(np.count_nonzero(hdus["dq"].data))
    with open_fits(folder/names[1],memmap=True) as hdus:
        hdus.verify("exception")
        if hdus[0].name!=f"CHAN{ifu}" or tuple(h.name for h in hdus[1:])!=("DATA","DQ","STAT"):
            raise ValueError(f"Image geometry differs for IFU {ifu}")
    if ifu=="24":
        comparisons={}
        for name,fields in ((names[0],fields),(names[1],("DATA","DQ","STAT"))):
            if read_digest(pilot/name) not in {
                "179ca98ace4fca3159394d34ae84107335a2ef0b401541eb9b1835420587367f",
                "9bff8134325c353f1ac6d0a3f02739199425f8f130d5c562061ec57dd7631c4e",
            }:
                raise ValueError("Original pilot digest differs")
            with open_fits(pilot/name,memmap=True) as one, open_fits(folder/name,memmap=True) as full:
                comparisons[name]={f:bool(np.array_equal(one[f].data,full[f].data,equal_nan=True)) for f in fields}
        record["pilotArrayEquality"]=comparisons
    (folder/"riscontro.json").write_text(json.dumps(record,indent=2,sort_keys=True)+"\n",encoding="utf-8")

with disk.open("rb") as file:
    for ifu,record in sorted(records.items()):
        committed=archive/f"IFU-{ifu}"
        if committed.exists():
            already=json.loads((committed/"riscontro.json").read_bytes())
            if not all(already[key]==value for key,value in record.items()):
                raise ValueError(f"Prior archive mismatch for IFU {ifu}")
            continue
        temporary=Path(tempfile.mkdtemp(prefix=f"IFU-{ifu}-incomplete-",dir=archive))
        extract_ifu(ifu,record,temporary,file)
        temporary.rename(committed)
        print(f"IFU {ifu} verified: {record['rows']} rows",flush=True)
print(f"{len(records)} durable IFU slots advertised")
