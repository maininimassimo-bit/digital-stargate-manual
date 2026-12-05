"""Audit the two native scibasic runs and their scientific FITS payloads."""
from hashlib import file_digest,sha256
import json
from pathlib import Path
import re
import shutil
import sys
import tarfile

work,runtime,archive=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
from astropy.io.fits import open as open_fits

lines=(work/"serial.log").read_text(encoding="utf-8").splitlines()
def unique(pattern):
    found=[m[1] for l in lines if (m:=re.fullmatch(pattern,l))]
    if len(found)!=1:
        raise ValueError(f"No unique transfer marker: {pattern}")
    return found[0]

if lines.count("DSG_OBJECT_CONTROL_OK")!=1 or any(l.startswith("DSG_OBJECT_CONTROL_ABORT") for l in lines):
    raise ValueError("Both runs and transfer must be confirmed")
size=int(unique(r"DSG_OBJECT_CONTROL_BYTES=(\d+)"))
if not 0<size<1536*1024**2:
    raise ValueError("Transfer size outside declared bounds")
expected_tar=unique(r"([0-9a-f]{64})  result\.tar")
left=size
checksum=sha256()
disk=work/"output.raw"
with disk.open("rb") as file:
    while left:
        block=file.read(min(left,4*1024*1024))
        if not block:
            raise EOFError("Guest transfer incomplete")
        checksum.update(block)
        left-=len(block)
if checksum.hexdigest()!=expected_tar:
    raise ValueError("Guest transfer digest mismatch")

fields={
    "PIXTABLE_OBJECT_0001-24.fits":("xpos","ypos","lambda","data","stat","dq","origin","PIXTABLE_FLAT_FIELD"),
    "OBJECT_RED_0001-24.fits":("DATA","DQ","STAT"),
}
expected={"packages.txt","plugin.sha256"}
for variant in ("without","with"):
    expected.update({f"{variant}/{name}" for name in (*fields,"execution.log","products.sha256","exit-code.txt")})
with tarfile.open(disk,mode="r:") as tar:
    entries=tar.getmembers()
    if len(entries)!=len(expected) or {e.name for e in entries}!=expected or any(
        not e.isfile() or e.size<=0 or e.offset_data+e.size>size for e in entries
    ):
        raise ValueError("Unexpected transfer inventory")
    for e in entries:
        target=archive/e.name
        target.parent.mkdir(exist_ok=True)
        with tar.extractfile(e) as source, target.open("xb") as file:
            shutil.copyfileobj(source,file,1024*1024)
hashes={}
for variant in ("without","with"):
    d=archive/variant
    if (d/"exit-code.txt").read_text().strip()!="0":
        raise ValueError(f"Native recipe failed: {variant}")
    verified={}
    for line in (d/"products.sha256").read_text().splitlines():
        digest,name=line.split("  ",1)
        if name not in fields or name in verified:
            raise ValueError("Unexpected product hash")
        with (d/name).open("rb") as file:
            if file_digest(file,"sha256").hexdigest()!=digest:
                raise ValueError(f"Archived product mismatch: {variant}/{name}")
        verified[name]=digest
    if verified.keys()!=fields.keys():
        raise ValueError("Product hashes incomplete")
    hashes[variant]=verified

def span_hash(file,info):
    checksum=sha256()
    file.seek(info["datLoc"])
    left=info["datSpan"]
    while left:
        data=file.read(min(left,4*1024*1024))
        if not data:
            raise EOFError("FITS data span")
        checksum.update(data)
        left-=len(data)
    return checksum.hexdigest()
comparisons={}
metadata={}
scientific_key=re.compile(r"^(?:BUNIT|EXPTIME|RA|DEC|MJD-OBS|CR(?:PIX|VAL)\d+|CT(?:YPE|UNIT)\d+|(?:CD|PC)\d+_\d+|CDELT\d+|ESO (?:DRS MUSE|QC|INS|TEL) )")
def scientific_header(hdu):
    return {card.keyword:str(card.value) for card in hdu.header.cards if scientific_key.match(card.keyword)}
for name,keys in fields.items():
    p=archive/"without"/name
    q=archive/"with"/name
    with p.open("rb") as f, q.open("rb") as g, open_fits(p) as fh, open_fits(q) as gh:
        fh.verify("exception")
        gh.verify("exception")
        if fh[0].name!="CHAN24" or gh[0].name!="CHAN24":
            raise ValueError("Expected IFU 24 products")
        differences={}
        for key in keys:
            i,j=fh.fileinfo(fh.index_of(key)),gh.fileinfo(gh.index_of(key))
            h1,h2=span_hash(f,i),span_hash(g,j)
            differences[key]=dict(without=h1,withControl=h2,identical=h1==h2 and i["datSpan"]==j["datSpan"])
        comparisons[name]=differences
        meta_match={}
        for key in ("CHAN24",*keys):
            a=scientific_header(fh[key])
            b=scientific_header(gh[key])
            diff=sorted(item for item in a.keys()|b.keys() if a.get(item)!=b.get(item))
            meta_match[key]=dict(compared=max(len(a),len(b)),differentKeys=diff)
        metadata[name]=meta_match

equal=all(item["identical"] for group in comparisons.values() for item in group.values())
report=dict(
    scope="MUSE 2.8.7 scibasic, real OBJECT exposure MUSE.2014-08-19T09:10:05.503, IFU 24",
    testModelStatus="NONCONVERGED_MODEL_TEST_ONLY",
    recipesCompleted=True,
    controlPayloadsIdentical=equal,
    scientificMetadataIdentical=not any(item["differentKeys"] for group in metadata.values() for item in group.values()),
    fullScienceCalibrationProved=False, scipostExecuted=False, scientificMetadata=metadata,
    products=hashes,
    payloads=comparisons,
    archiveBytes=size,
    archiveSha256=expected_tar,
    recipeSha256=(archive/"plugin.sha256").read_text().split()[0],
)
with (archive/"riscontro.json").open("x",encoding="utf-8") as file:
    json.dump(report,file,indent=2,sort_keys=True)
print(json.dumps({key:report[key] for key in ("controlPayloadsIdentical","archiveBytes","recipeSha256")}))
