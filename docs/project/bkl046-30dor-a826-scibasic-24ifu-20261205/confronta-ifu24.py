"""Compare the FITS payload bytes from the IFU 24 pilot and full-input run."""
from hashlib import file_digest,sha256
import json
from pathlib import Path
import sys

pilot,repeat,runtime,out=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
from astropy.io.fits import open as open_fits

inputs={
    "PIXTABLE_SKY_0001-24.fits":(
        "179ca98ace4fca3159394d34ae84107335a2ef0b401541eb9b1835420587367f",
        "acde76a92cac61a0f1ca56b275a53089ac3cf98d39714611e527fc3b641fdf7a",
        ("xpos","ypos","lambda","data","stat","dq","origin","PIXTABLE_FLAT_FIELD")),
    "SKY_RED_0001-24.fits":(
        "9bff8134325c353f1ac6d0a3f02739199425f8f130d5c562061ec57dd7631c4e",
        "37544af193ac0d5de684dc7a13d17b32539a84a92f0c318b5351cef11c661467",
        ("DATA","DQ","STAT")),
}
def payload(file,info):
    file.seek(info["datLoc"])
    left=info["datSpan"]
    checksum=sha256()
    while left:
        chunk=file.read(min(left,4*1024*1024))
        if not chunk:
            raise EOFError("FITS data span")
        checksum.update(chunk)
        left-=len(chunk)
    return checksum.hexdigest()
records={}
for name,(pin1,pin2,fields) in inputs.items():
    p=pilot/name
    q=repeat/name
    with p.open("rb") as f, q.open("rb") as g, open_fits(p) as fh, open_fits(q) as gh:
        if [file_digest(z,"sha256").hexdigest() for z in (f,g)]!=[pin1,pin2]:
            raise ValueError(f"Unexpected file revision: {name}")
        records[name]={}
        for field in fields:
            l,r=fh.fileinfo(fh.index_of(field)),gh.fileinfo(gh.index_of(field))
            x,y=payload(f,l),payload(g,r)
            records[name][field]=dict(pilotSha256=x,fullInputSha256=y,
                                      identical=x==y and l["datSpan"]==r["datSpan"],
                                      pilotBytes=l["datSpan"],fullInputBytes=r["datSpan"])
with out.open("x",encoding="utf-8") as file:
    json.dump(dict(ifu=24,payloadIncludingFitsPadding=records,
              dataPayloadsIdentical=all(r["identical"] for fields in records.values() for r in fields.values())),
              file,indent=2,sort_keys=True)
