"""Locate SMP31 in full Mosaic II masks and fetch the corresponding science CCDs."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import md5, sha256
import json
from pathlib import Path
import runpy
import sys
from urllib.request import build_opener, ProxyHandler, Request

from astropy.io import fits


BASE = "https://astroarchive.noirlab.edu/api/retrieve"
CAP = 32_000_000


def mask(folder,row,download):
    parent=row["md5sum"]
    name=Path(row["archive_filename"]).name
    path=folder/name
    if download and not path.exists():
        req=Request(f"{BASE}/{parent}/",headers={"User-Agent":"DigitalStarGate-archive-audit"})
        with build_opener(ProxyHandler({})).open(req,timeout=50) as reply:
            data=reply.read(CAP+1)
        if len(data)>CAP or md5(data).hexdigest()!=parent:
            raise ValueError(f"{name}: full-mask MD5 does not match archive")
        with path.open("xb") as file:
            file.write(data)
    if path.stat().st_size>CAP:
        raise ValueError("Full-mask exceeds byte bound")
    data=path.read_bytes()
    if md5(data).hexdigest()!=parent:
        raise ValueError(f"{name}: local mask does not match archive")
    return path,dict(file=name,bytes=len(data),archiveMd5=parent,sha256=sha256(data).hexdigest())


def run(folder,download):
    verify=runpy.run_path(str(folder/"verifica.py"))
    pairs={}
    for row in verify["rows"]():
        group=pairs.setdefault(row["file_dateobs"],{})
        if row["prod_type"] in group:
            assert group[row["prod_type"]]["md5sum"]==row["md5sum"]
        group[row["prod_type"]]=row
    times=sorted(pairs)
    with ThreadPoolExecutor(max_workers=3) as pool:
        complete=list(pool.map(lambda time:mask(folder,pairs[time]["dqmask"],download),times))
    observations=[]
    for when,(path,record) in zip(times,complete,strict=True):
        group=pairs[when]
        located, inventory, results = [],[],[]
        with fits.open(path,memmap=False) as stack:
            for index,hdu in enumerate(stack):
                if hdu.header.get("NAXIS",0)!=2:
                    continue
                w,_=verify["wcs_for"](hdu,stack)
                x,y=map(float,w.world_to_pixel(verify["SOURCE"]))
                nx,ny=hdu.header["NAXIS1"],hdu.header["NAXIS2"]
                data=dict(index=index,detector=hdu.header.get("EXTNAME"),xy=[x,y],
                          inside=0<=x<nx and 0<=y<ny, marginPixels=min(x,y,nx-1-x,ny-1-y))
                inventory.append(data)
                if data["inside"]:
                    located.append(data)
        for data in located:
            idx=data["index"]
            payload={}
            for role,row in group.items():
                derived=row|{"hdu_idx":idx,"url":f"{BASE}/{row['md5sum']}/?hdus=0,{idx}"}
                payload[role]=verify["acquire"](folder,derived,download)
            sci,science=payload["image"]
            dq,quality=payload["dqmask"]
            row=verify["inspect"](sci,dq,science,quality)
            assert row["targetWithinDetector"] and row["targetPixelXY"]==data["xy"]
            results.append(dict(hduIndex=idx,**row))
        observations.append(dict(dateUtc=when,fullMask=record,fullMaskDetectors=inventory,pairedDetectors=results))
    return dict(schema="BKL046_SMP31_MOSAIC_II_FULL_MASK_GEOMETRY_V1",siaSha256=verify["SIA_SHA"],
                independentInstrumentAndEpoch=True,sameBandpassAsDeMCELS=False,
                scientificClosure=False,observations=observations)


if __name__=="__main__":
    folder,out=map(Path,sys.argv[1:3])
    data=run(folder,sys.argv[3]=="acquire")
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(data,f,indent=2,allow_nan=False)
        f.write("\n")

