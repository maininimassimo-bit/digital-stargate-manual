from concurrent.futures import ThreadPoolExecutor,as_completed
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import sys
import urllib.parse
import urllib.request
from uuid import uuid4

runtime,archive,target=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
from astropy.io import fits

products=archive/"BKL046-N11B-HST-copertura-continuo-20261203"
destination=target/"flc"
destination.mkdir(exist_ok=True)
endpoint="https://mast.stsci.edu/api/v0.1/Download/file"
mapping={}
for visit in ("01","02"):
    for band in ("f550m","f658n","f660n","f814w"):
        combined=products/f"hst_9419_{visit}_acs_wfc_{band}.fits"
        header=fits.getheader(combined,0)
        files=sorted({header[k].split("[")[0] for k in header if len(k)==8 and
                      k.startswith("D") and k[1:4].isdigit() and k.endswith("DATA")})
        if len(files)!=(3 if band=="f550m" else 2) or not all(
                len(f)==18 and f.startswith("j8dj") and f.endswith("_flc.fits") for f in files):
            raise ValueError(f"Unexpected exposure mapping {combined.name}: {files}")
        for name in files:
            if name in mapping:
                raise ValueError(f"Exposure appears in more than one mosaic: {name}")
            mapping[name]=(visit,band,combined.name)


def download(name):
    visit,band,combined=mapping[name]
    url=endpoint+"?"+urllib.parse.urlencode({"uri":"mast:HST/product/"+name})
    temporary=destination/f"{name}.{uuid4().hex}.partial"
    sha=hashlib.sha256()
    size=0
    with urllib.request.urlopen(url,timeout=45) as response, temporary.open("xb") as out:
        if response.status!=200:
            raise ValueError(f"Unexpected delivery status {name}")
        content_length=response.headers.get("Content-Length")
        for chunk in iter(lambda:response.read(1_048_576),b""):
            size+=len(chunk)
            if size>402_653_184:
                raise ValueError(f"Exposure exceeds size cap {name}")
            sha.update(chunk)
            out.write(chunk)
    if size<1_048_576 or content_length and size!=int(content_length):
        raise ValueError(f"Unexpected complete file size {name}")
    with fits.open(temporary,mode="readonly",memmap=True) as hd:
        if hd[0].header["ROOTNAME"].lower()!=name.split("_")[0] or str(hd[0].header["PROPOSID"])!="9419":
            raise ValueError(f"Delivery does not identify exposure {name}")
        for version in (1,2):
            h=hd["DQ",version].header
            if h["NAXIS"]!=2 or h["BITPIX"]!=16:
                raise ValueError(f"Unexpected detector DQ format {name}")
    temporary.rename(destination/name)
    result=dict(name=name,url=url,visit=visit,band=band,combined=combined,byteLength=size,
                sha256=sha.hexdigest(),deliveredUtc=datetime.now(timezone.utc).isoformat())
    with (destination/f"{name}.json").open("x",encoding="utf-8") as out:
        json.dump(result,out,indent=2)
    return result


def acquire(name):
    final=destination/name
    receipt=destination/f"{name}.json"
    if final.exists() or receipt.exists():
        if not (final.is_file() and receipt.is_file()):
            raise ValueError(f"Incomplete prior delivery {name}")
        answer=json.loads(receipt.read_bytes())
        with final.open("rb") as stream:
            digest=hashlib.file_digest(stream,"sha256").hexdigest()
        if answer["name"]!=name or final.stat().st_size!=answer["byteLength"] or digest!=answer["sha256"]:
            raise ValueError(f"Existing delivery differs {name}")
        return answer
    return download(name)


if len(mapping)!=18:
    raise ValueError("Unexpected count of unique exposures")
results=[]
with ThreadPoolExecutor(max_workers=4) as pool:
    jobs={pool.submit(acquire,name):name for name in mapping}
    for future in as_completed(jobs):
        result=future.result()
        results.append(result)
        print(f"{result['name']} {result['byteLength']} {len(results)}/{len(mapping)}",flush=True)
report=dict(schema="BKL046_N11B_ACS_MAST_FLC_ACQUISITION_V1",products=sorted(results,key=lambda row:row["name"]),
            totalBytes=sum(row["byteLength"] for row in results),nativeExecutions=0)
with (target/"acquisizione.json").open("x",encoding="utf-8") as out:
    json.dump(report,out,indent=2)