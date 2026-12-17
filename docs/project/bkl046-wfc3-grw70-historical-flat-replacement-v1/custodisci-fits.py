import json,shutil,sys,os
from hashlib import file_digest
from pathlib import Path
from uuid import uuid4

def sha(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()

def verify(path,row):
    if path.stat().st_size!=row["bytes"] or sha(path)!=row["sha256"]:
        raise ValueError(f"FITS copy differs: {path}")

def main():
    root,dest=map(Path,sys.argv[1:])
    manifest=root/"acquisizione.json"
    payload=json.loads(manifest.read_bytes())
    mirror=dest/"source"
    mirror.mkdir(parents=True,exist_ok=True)
    for row in payload["files"]:
        src=root/"source"/row["filename"]
        target=mirror/row["filename"]
        verify(src,row)
        if not target.exists():
            scratch=target.with_suffix("."+uuid4().hex+".partial")
            try:
                with src.open("rb") as f,scratch.open("xb") as g:
                    shutil.copyfileobj(f,g,1024**2)
                verify(scratch,row)
                os.rename(scratch,target)
            finally:
                scratch.unlink(missing_ok=True)
        verify(target,row)
    receipt=dict(acquisitionSha256=sha(manifest),verifiedCopies=2,files=len(payload["files"]),
                 bytes=sum(v["bytes"] for v in payload["files"]))
    raw=(json.dumps(receipt,sort_keys=True,indent=2)+"\n").encode()
    out=root/"custodia-fits.json"
    if out.exists():
        if out.read_bytes()!=raw:
            raise ValueError("Existing FITS receipt differs")
    else:
        with out.open("xb") as f:
            f.write(raw)
    print(json.dumps(receipt,sort_keys=True),flush=True)
if __name__=="__main__":
    main()
