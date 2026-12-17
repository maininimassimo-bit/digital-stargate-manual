"""Recover an interrupted ESO transfer with verified ranges and overlap checks."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest,sha256
import json
from pathlib import Path
import shutil
import sys
import time
from urllib.error import URLError
from urllib.request import Request,urlopen
from uuid import uuid4

root, work = map(Path,sys.argv[1:3])
category = sys.argv[3]
prior=root/"BKL046-30Dor-A826-tabelle-effettive-ESO-20261204"
pin="b049e64409a36bcbed5cdf27ad536b4b9d192d96066aa06354eaa02abc820499"
ledger=(prior/"riscontro-calibrazioni.json").read_bytes()
if sha256(ledger).hexdigest()!=pin:
    raise ValueError("Pinned calibration inventory changed")
record,=[r for r in json.loads(ledger)["candidateFiles"] if not r["fullArtifact"] and r["category"]==category]
prefix=(prior/record["archivedFile"]).read_bytes()
if sha256(prefix).hexdigest()!=record["sha256"]:
    raise ValueError("Pinned original prefix differs")
name=Path(record["archivedFile"]).stem
size=record["availableArchiveBytes"]
part=work/(name+".part")
final=work/(name+".fits")
if final.exists():
    raise ValueError("Complete artifact already exists")
current=part.stat().st_size
with part.open("rb") as f:
    if current<len(prefix) or current>=size or f.read(len(prefix))!=prefix:
        raise ValueError("Initial partial file differs")
# Overlap each range with the preceding range or existing partial file.
overlap=4096
chunk_size=64*1024*1024
ranges=[(start,min(start+chunk_size,size)) for start in range(current,size,chunk_size)]
segments=work/(name+"-range-pieces")
segments.mkdir(exist_ok=True)

def request_range(pair):
    start,end=pair
    first=start-overlap
    leaf=segments/f"{first}-{end-1}.range"
    target_size=end-first
    if not leaf.exists():
        headers={"Accept-Encoding":"identity","Range":f"bytes={first}-{end-1}"}
        expected=f"bytes {first}-{end-1}/{size}"
        for attempt in range(3):
            temp=leaf.with_name(f"{leaf.name}.{uuid4().hex}.part")
            try:
                with urlopen(Request(record["url"],headers=headers),timeout=45) as response:
                    if response.status!=206 or response.headers.get("Content-Range")!=expected:
                        raise ValueError("Server returned a different byte range")
                    with temp.open("xb") as writer:
                        remaining=target_size
                        while remaining:
                            block=response.read(min(4*1024*1024,remaining))
                            if not block:
                                raise EOFError(f"Truncated byte range at {end-remaining}")
                            writer.write(block)
                            remaining-=len(block)
                        if response.read(1):
                            raise ValueError("Server exceeded its byte range")
                temp.rename(leaf)
                break
            except (TimeoutError,EOFError,ConnectionError,URLError):
                if attempt==2:
                    raise
                time.sleep(2**attempt)
        if end==size or (start-current)//chunk_size%8==0:
            print(f"{category} range {first}-{end-1} verified",flush=True)
    if leaf.stat().st_size!=target_size:
        raise ValueError("Archived segment length changed")
    return leaf

with ThreadPoolExecutor(max_workers=5) as pool:
    pieces=list(pool.map(request_range,ranges))
assembled=work/(name+".assembled")
with part.open("rb") as initial, assembled.open("xb+") as f:
    shutil.copyfileobj(initial,f,length=4*1024*1024)
    if f.tell()!=current:
        raise ValueError("Old partial changed during new transfer")
    for (start,end),piece in zip(ranges,pieces,strict=True):
        f.seek(start-overlap)
        expected=f.read(overlap)
        with piece.open("rb") as source:
            if source.read(overlap)!=expected:
                raise ValueError(f"Range overlap differs at {start}")
            shutil.copyfileobj(source,f,length=4*1024*1024)
        if f.tell()!=end:
            raise ValueError(f"Range assembly differs at {end}")
    f.seek(0)
    if f.read(len(prefix))!=prefix:
        raise ValueError("Assembled prefix differs")
    f.seek(0)
    computed=file_digest(f,"sha256").hexdigest()
if assembled.stat().st_size!=size:
    raise ValueError("Assembled archive size changed")
assembled.rename(final)
report=dict(category=category, archiveID=record["archiveID"],size=size,source=record["url"],
            activePartialPrefixSha256=record["sha256"],sha256=computed,segments=len(pieces),
            resumedAt=current,overlapBytes=overlap,file=final.name)
with (work/f"{category}-ripresa.json").open("x",encoding="utf-8",newline="\n") as f:
    print(json.dumps(report,indent=2,sort_keys=True),file=f)
