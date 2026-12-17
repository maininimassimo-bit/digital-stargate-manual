"""Acquire exact raw, full DQ and small science products for the selected pair."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from urllib.parse import urlencode

HERE=Path(__file__).resolve().parent
DEST=Path(r"U:\coordinatore-r4-bkl046\BKL046-ZTF-M20-Coppia-Indipendente-20261207")
SCREEN="739ad1659a74394161fb6273eea3f2522b472601020ef5e5861ade5354eaeda5"
CONTROL="22d4d6bb53d0d2459a9f8558c6601e90e8d816fe317e6498435948734164fea3"
ENDPOINT="https://irsa.ipac.caltech.edu/ibe/data/ztf/products/"


def need(ok,message):
    if not ok:
        raise ValueError(message)


def digest(value):
    return sha256(value).hexdigest()


def read(path,sha):
    value=path.read_bytes()
    need(digest(value)==sha,f"Pinned input changed: {path.name}")
    return json.loads(value)


def tasks():
    pair=read(HERE/"riscontro.json",SCREEN)["selected"]
    need((pair["bright"],pair["quiet"])==("20180731263356","20180519439363"),"Selection changed")
    path=HERE.parent/"BKL046-ZTF-M20-Controllo-Contemporaneo-20261207"/"simultaneo"/"piano-controlli.json"
    controls=read(path,CONTROL)
    centers={row["ccd"]:row["cutoutCenter"] for row in controls["selected"]}
    centers[8]=(269.8416837542,-24.6847858830)
    out=[]
    for ref in (pair["bright"],pair["quiet"]):
        date=f"{ref[:4]}/{ref[4:8]}/{ref[8:]}/"
        for ccd,(ra,dec) in sorted(centers.items()):
            prefix=f"ztf_{ref}_000282_zr_c{ccd:02d}_o"
            for role,suffix,kind in (("raw",".fits.fz","raw"),("mask","_q1_mskimg.fits","sci"),
                                     ("scienceCutout","_q1_sciimg.fits","sci")):
                filename=prefix+suffix
                url=ENDPOINT+kind+"/"+date+filename
                if role=="scienceCutout":
                    url+="?"+urlencode(dict(center=f"{ra:.10f},{dec:.10f}",size="360arcsec",gzip="false"))
                out.append(dict(ref=ref,ccd=ccd,role=role,file=filename,url=url))
    return out


def verify(raw,row,fits,np):
    role=row["role"]
    prefix=f"ztf_{row['ref']}_000282_zr_c{row['ccd']:02d}_o"
    with fits.open(BytesIO(raw),memmap=False) as ff:
        ff.verify("exception")
        h=ff[0].header
        need(h["ORIGNAME"]==prefix+".fits" and h["FILTERID"]==2,"FITS identity differs")
        if role=="raw":
            need(h["CCD_ID"]==row["ccd"] and len(ff)==9
                 and ff[1].header["AMP_ID"]==ff[5].header["AMP_ID"]==0
                 and ff[1].data.shape==(3080,3072) and ff[5].data.shape==(3080,30),"Raw image/overscan geometry differs")
            shape=ff[1].data.shape
        else:
            image=ff[0].data
            shape=image.shape
            if role=="mask":
                need( len(raw)==18941760 and shape==(3080,3072) and np.issubdtype(image.dtype,np.integer)
                     and np.count_nonzero(image==0)>0,"DQ geometry differs")
            else:
                need(h["CCDID"]==row["ccd"] and h["QID"]==1
                     and all(320<=dimension<=395 for dimension in shape)
                     and np.isfinite(image).any(),"Cutout geometry differs")
        return dict(row,bytes=len(raw),sha256=digest(raw),obsjd=h["OBSJD"],shape=shape,status="VERIFIED")


def get(row,fits,np):
    final=DEST/row["file"]
    partial=DEST/(row["file"]+".partial")
    if final.exists():
        return verify(final.read_bytes(),row,fits,np)
    command=["curl.exe","--fail","--silent","--show-error","--retry","2","--max-time","60",
             "--max-filesize","50000000","--output",str(partial),row["url"]]
    result=subprocess.run(command,capture_output=True,timeout=195)
    if result.returncode:
        return dict(row,status="HTTP_ERROR",exitCode=result.returncode,diagnostic=result.stderr.decode(errors="replace").strip())
    verified=verify(partial.read_bytes(),row,fits,np)
    partial.rename(final)
    return verified


def main(output,workers,fits,np):
    rows=tasks()
    need(len(rows)==24,"Unexpected product roster")
    with ThreadPoolExecutor(max_workers=workers) as pool:
        results=list(pool.map(lambda row:get(row,fits,np),rows))
    for ref in {row["ref"] for row in rows}:
        times={row["obsjd"] for row in results if row["ref"]==ref and row["status"]=="VERIFIED"}
        need(len(times)<=1,"Archive products do not share exact observation time")
    payload=dict(schema="BKL046_ZTF_M20_INDEPENDENT_EXPOSURE_ACQUISITION_V1",screenSha256=SCREEN,
                 rows=results,complete=all(row["status"]=="VERIFIED" for row in results),nativeExecutions=0)
    with output.open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(payload,writer,indent=2,sort_keys=True,allow_nan=False)
        writer.write("\n")


if __name__=="__main__":
    sys.path.insert(0,str(HERE.parent/"BKL046-ACS-WFC-runtime-7.2.0"))
    import numpy as np
    from astropy.io import fits
    main(Path(sys.argv[1]),int(sys.argv[2]),fits,np)
