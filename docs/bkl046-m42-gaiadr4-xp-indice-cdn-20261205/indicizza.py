"""Locate M42 Gaia DR4 spectra by actual source_id Parquet row-group statistics."""
import csv
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import StringIO
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from urllib.request import Request, urlopen

LIST_PIN="a6c9e774b0c7a5caee99d0a68d3f87cd9ba5034bcdfb4ffe964a122d4fe38b49"
CROSS_PIN="8a4170570cb1327f74412d51dc7feddf0ef48572bfc00fd8c5580ade4e42c25d"
CDN="https://cdn.gea.esac.esa.int/Gaia/gdr4/Spectroscopy/XpContinuousMeanSpectrum/"
REGION=re.compile(r"\./data/region=([0-9a-b][0-3]{2,6})/sector_\d+/XpContinuousMeanSpectrum_[0-9a-b_]+\.parquet",re.IGNORECASE)


def pinned(path,wanted):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=wanted:
        raise ValueError(f"Pin differs for {path.name}")
    return raw.decode("utf-8-sig")


def region_key(source):
    tile=source>>35
    return format(tile>>24,"x")+"".join(str((tile>>bit)&3) for bit in range(22,-1,-2))


def range_read(url,begin,end,size,etag=None):
    headers={"Range":f"bytes={begin}-{end}","Accept-Encoding":"identity"}
    if etag:
        headers["If-Match"]=etag
    with urlopen(Request(url,headers=headers),timeout=10) as response:
        current=response.headers["ETag"]
        if response.status!=206 or response.headers["Content-Range"]!=f"bytes {begin}-{end}/{size}" or not current or (etag and current!=etag):
            raise ValueError("Remote object identity or range differs")
        raw=response.read(end-begin+2)
        if len(raw)!=end-begin+1:
            raise ValueError("Range length differs")
        return raw,current


def metadata(item):
    path,size=item
    end,etag=range_read(CDN+path,size-8,size-1,size)
    count=int.from_bytes(end[:4],"little")
    if end[4:]!=b"PAR1" or not 0<count<2_000_000 or count+12>size:
        raise ValueError("Malformed Parquet footer tail")
    footer,_=range_read(CDN+path,size-8-count,size-9,size,etag)
    return path,size,etag,footer,end


def main():
    directory,runtime,vc,output=map(Path,sys.argv[1:])
    handle=os.add_dll_directory(str(vc))
    sys.path.insert(0,str(runtime))
    import duckdb
    sources=[int(r["source_id"]) for r in csv.DictReader(StringIO(pinned(directory/"dr4-crossmatch.csv",CROSS_PIN)))
             if r["probable_match"]=="true"]
    lookup={}
    for line in pinned(directory/"cdn-xp-sizes.txt",LIST_PIN).splitlines():
        path,size=line.split("\t")
        match=REGION.fullmatch(path)
        if not match:
            raise ValueError("Unexpected public index path")
        lookup.setdefault(match[1].lower(),[]).append((path[2:],int(size)))
    groups={}
    for source in sources:
        region=max((key for key in lookup if region_key(source).startswith(key)),key=len)
        groups.setdefault(region,[]).append(source)
    chosen=[item for region in groups for item in lookup[region]]
    if len(set(sources))!=44 or len(chosen)!=238:
        raise ValueError("Unexpected M42 partitioning")
    matches={source:[] for source in sources}
    receipts=[]
    with ThreadPoolExecutor(max_workers=10) as workers, tempfile.TemporaryDirectory(prefix="gaia-xp-metadata-") as temp, duckdb.connect() as db:
        work=Path(temp)/"footer.parquet"
        for path,size,etag,footer,end in workers.map(metadata,chosen):
            work.write_bytes(b"PAR1"+footer+end)
            region=REGION.fullmatch("./"+path)[1].lower()
            bounds=db.execute("SELECT row_group_id,stats_min_value,stats_max_value FROM parquet_metadata(?) WHERE path_in_schema='source_id' ORDER BY row_group_id",[str(work)]).fetchall()
            if not bounds or any(lo is None or hi is None or int(lo)>int(hi) for _,lo,hi in bounds):
                raise ValueError("Missing or invalid source_id statistics")
            for row,lo,hi in bounds:
                for source in groups[region]:
                    if int(lo)<=source<=int(hi):
                        matches[source].append({"object":path,"rowGroup":row,"objectSize":size,"etag":etag})
            receipts.append({"object":path,"bytesRead":len(footer)+8,"etag":etag,"footerSha256":sha256(footer+end).hexdigest()})
    if any(len(values)!=1 for values in matches.values()):
        raise ValueError("A requested source lacks a unique candidate row group")
    result={"schema":"BKL046_M42_DR4_XP_CDN_INDEX_V1","catalogIndexSha256":LIST_PIN,"crossMatchSha256":CROSS_PIN,
            "sourceCount":len(sources),"candidateRows":matches,"footerReceipts":receipts,
            "sourceRecordsRead":0,"availableCompleteObjects":len(chosen),
            "projectedCompleteTransferBytes":sum(size for _,size in chosen),
            "footerTransferBytes":sum(row["bytesRead"] for row in receipts)}
    with output.open("x",encoding="utf-8",newline="\n") as out:
        print(json.dumps(result,indent=2,sort_keys=True,allow_nan=False),file=out)
    handle.close()


if __name__=="__main__":
    main()