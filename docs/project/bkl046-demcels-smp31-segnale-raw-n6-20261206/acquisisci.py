"""Read the N6 raw detector for the two newly recovered SMP31 DECam exposures."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import sys
from urllib.request import build_opener, ProxyHandler, Request

from astropy.io import fits


BASE="https://astroarchive.noirlab.edu/api/retrieve"
SOURCE="9ae70b6a0b82c42ce4ff75144bffa8f37c43f35860699275e0ef1a37970636e1"
IDS={"c4d_190109_045932":810107,"c4d_190109_050549":810113}
CAP=26_000_000


def retrieve(folder,item,download):
    observation=item["observation"]
    exp=IDS[observation]
    raw,=[r for r in item["availableProducts"] if r["proc_type"]=="raw"]
    p=raw["md5sum"]
    if (not re.fullmatch(r"[a-f0-9]{32}",p) or raw["prod_type"]!="image"
        or raw["proposal"]!="2018B-0908" or not raw["original_filename"].endswith(f"DECam_{exp:08}.fits.fz")
        or raw["url"]!=f"{BASE}/{p}/"):
        raise ValueError(f"{exp}: raw product identity differs")
    idx=39
    uri=f"{BASE}/{p}/?hdus=0,{idx}"
    dest=folder/f"decam-{exp}-raw-N6.fits"
    if download and not dest.exists():
        req=Request(uri,headers={"User-Agent":"DigitalStarGate-archive-audit"})
        with build_opener(ProxyHandler({})).open(req,timeout=55) as f:
            data=f.read(CAP+1)
        if not data.startswith(b"SIMPLE  =") or len(data)>CAP:
            raise ValueError("Unexpected partial FITS")
    else:
        if dest.stat().st_size>CAP:
            raise ValueError("Stored FITS exceeds bound")
        data=dest.read_bytes()
    with fits.open(io.BytesIO(data),memmap=False) as stack:
        assert len(stack)==2 and stack[0].header["EXPNUM"]==exp
        h=stack[1].header
        if (h.get("CCDNUM"),h.get("EXTNAME"))!=(37,"N6"):
            raise ValueError(f"{exp}: unexpected CCD {h.get('CCDNUM')} {h.get('EXTNAME')}")
        keys=("CCDNUM","EXTNAME","DATASEC","DATASECA","DATASECB","DETSEC","DETSECA","DETSECB",
              "SATURATA","SATURATB","SATURATE","GAIN","GAINA","GAINB","AMPSECA","AMPSECB",
              "BIASSECA","BIASSECB","TRIMSEC","TRIMSECA","TRIMSECB","BZERO","BSCALE","BUNIT")
        headers={k:h[k] for k in keys if k in h}
    if download and not dest.exists():
        with dest.open("xb") as f:
            f.write(data)
    return dict(observation=observation,exposure=exp,archiveParentMd5=p,archiveHdu=idx,
                file=dest.name,bytes=len(data),sha256=sha256(data).hexdigest(),url=uri,header=headers)


def run(folder,download):
    basis=folder.parent/"BKL046-DeMCELS-SMP31-file-esclusi-20261206/ricerca.json"
    payload=basis.read_bytes()
    if sha256(payload).hexdigest()!=SOURCE:
        raise ValueError("Pinned archive query differs")
    items=json.loads(payload)["results"]
    with ThreadPoolExecutor(max_workers=2) as pool:
        result=list(pool.map(lambda row:retrieve(folder,row,download),items))
    assert {r["observation"] for r in result}==set(IDS)
    return dict(schema="BKL046_SMP31_RAW_N6_CCD_PAIR_V1",metadataSha256=SOURCE,
                rawParentFullyDownloaded=False, scientificClosure=False, exposures=result)


if __name__=="__main__":
    folder,out=map(Path,sys.argv[1:3])
    data=run(folder,sys.argv[3]=="acquire")
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(data,f,indent=2,allow_nan=False)
        f.write("\n")

