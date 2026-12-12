"""Acquire and verify archival Mosaic II H-alpha detectors at the SMP31 position."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit
from urllib.request import build_opener, ProxyHandler, Request

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS
from astropy.wcs.utils import proj_plane_pixel_scales
import numpy as np


ROOT = Path(__file__).parent.parent
SIA = ROOT / "BKL046-DeMCELS-SMP31-pose-individuali-20261206/vohdu.json"
SIA_SHA = "75305186febbd9266bdebb8070a1e60a34cda959e44850b7774f90c9e90025a8"
SOURCE = SkyCoord(77.3342916667,-67.7903333333,unit="deg")
RADII = (1.5,2.5,3.5,10.)
MAX_BYTES = 48_000_000


def rows():
    raw = SIA.read_bytes()
    if sha256(raw).hexdigest()!=SIA_SHA:
        raise ValueError("Pinned archive query differs")
    r=[a for a in json.loads(raw)[1:] if a["instrument"]=="mosaic_2" and a["filter"]=="ha H-alpha c6009"
       and a["proposal"]=="2009B-0523" and a["proc_type"]=="instcal"]
    assert len(r)==8 and len({a["file_dateobs"] for a in r})==3
    return r


def acquire(folder,row,download):
    uri=urlsplit(row["url"])
    md5=row["md5sum"]
    idx=row["hdu_idx"]
    if (uri.scheme,uri.hostname,uri.path,uri.query)!=(
        "https","astroarchive.noirlab.edu",f"/api/retrieve/{md5}/",f"hdus=0,{idx}"):
        raise ValueError("Unexpected archive URL")
    name=Path(row["archive_filename"]).name.split(".")[0]+f"-hdu{idx:02d}.fits"
    path=folder/name
    if download and not path.exists():
        req=Request(row["url"],headers={"User-Agent":"DigitalStarGate-archive-audit"})
        with build_opener(ProxyHandler({})).open(req,timeout=50) as reply:
            assert urlsplit(reply.geturl()).hostname=="astroarchive.noirlab.edu"
            data=reply.read(MAX_BYTES+1)
        if not data.startswith(b"SIMPLE  =") or len(data)>MAX_BYTES:
            raise ValueError("Unexpected HTTP payload for one detector")
        with path.open("xb") as f:
            f.write(data)
    if path.stat().st_size>MAX_BYTES:
        raise ValueError("Local archive exceeds limit")
    data=path.read_bytes()
    desc=dict(file=name,subsetSha256=sha256(data).hexdigest(),bytes=len(data),parentArchiveMd5=md5,
              requestedHdu=idx,url=row["url"],archiveType=row["prod_type"])
    return path,desc


def header(h):
    fields=("INSTRUME","PROPID","FILTER","DATE-OBS","EXPTIME","OBSTYPE","EXTNAME","CCDNAME","IMAGEID",
            "DETECTOR","BPM","SATURATE","BUNIT","NAXIS1","NAXIS2")
    out={}
    for k in fields:
        if k in h:
            out[k]=h[k]
    return out


def wcs_for(ccd, parent):
    ext,primary=ccd.header,parent[0].header
    combined=fits.Header()
    combined["WCSAXES"]=2
    for key in ("CTYPE1","CTYPE2","CRPIX1","CRPIX2","CRVAL1","CRVAL2",
                "CD1_1","CD1_2","CD2_1","CD2_2","EQUINOX"):
        combined[key]=ext[key]
    combined["RADESYS"]=ext.get("RADESYS",primary.get("RADECSYS","FK5"))
    keys=sorted({k for h in (ext,primary) for k in h if k.startswith(("WAT1_","WAT2_"))})
    inherited=[k for k in keys if k not in ext]
    if set(inherited)!={"WAT1_001","WAT2_001"}:
        raise ValueError(f"Unexpected primary WAT cards: {inherited}")
    for key in keys:
        combined[key]=ext[key] if key in ext else primary[key]
    return WCS(combined).celestial,inherited


def inspect(sci,dq,science,quality):
    with fits.open(sci,memmap=False) as image,fits.open(dq,memmap=False) as mask:
        science["primaryHeader"]=header(image[0].header)
        quality["primaryHeader"]=header(mask[0].header)
        a,b=[h for h in image if h.header.get("NAXIS",0)==2],[h for h in mask if h.header.get("NAXIS",0)==2]
        if len(a)!=1 or len(b)!=1:
            raise ValueError("Archive reply does not contain exactly one 2D CCD")
        a,b=a[0],b[0]
        science["detectorHeader"]=header(a.header)
        quality["detectorHeader"]=header(b.header)
        w,science["inheritedPrimaryWAT"]=wcs_for(a,image)
        q,quality["inheritedPrimaryWAT"]=wcs_for(b,mask)
        if not w.has_celestial:
            raise ValueError("Science CCD has no celestial calibration")
        x,y=map(float,w.world_to_pixel(SOURCE))
        ny,nx=a.data.shape
        entry=dict(scienceImage=science,dataQuality=quality,ccdShape=[ny,nx],targetPixelXY=[x,y],
                   targetWithinDetector=0<=x<nx and 0<=y<ny,
                   pixelScaleArcsec=(proj_plane_pixel_scales(w)*3600).tolist())
        if a.data.shape!=b.data.shape:
            raise ValueError("Science and DQ CCD shape differ")
        if not entry["targetWithinDetector"]:
            return entry
        if not q.has_celestial:
            entry["exclusion"]="DQ has no celestial WCS to compare"
            return entry
        control=w.pixel_to_world([x,x+20,x],[y,y,y+20])
        qx,qy=q.world_to_pixel(control)
        error=float(np.max(np.hypot(qx-[x,x+20,x],qy-[y,y,y+20])))
        entry["scienceMaskWcsMaxErrorPixel"]=error
        if not np.isfinite(error) or error>.001:
            entry["exclusion"]="Science and DQ WCS differ"
            return entry
        i,j=round(x),round(y)
        if min(i,j,nx-1-i,ny-1-j)<50:
            entry["exclusion"]="Insufficient detector margin"
            return entry
        xx,yy=np.meshgrid(i+np.arange(-50,51),j+np.arange(-50,51))
        rr=SOURCE.separation(w.pixel_to_world(xx,yy)).arcsec
        values=a.data[yy,xx]
        flags=b.data[yy,xx]
        assert np.all(np.isfinite(flags)) and np.all(flags==np.floor(flags))
        if "EXTNAME" in a.header and "EXTNAME" in b.header:
            entry["extNameAgreement"]=a.header["EXTNAME"]==b.header["EXTNAME"]
        entry["centerDq"]=int(b.data[j,i])
        entry["centerScience"]=float(a.data[j,i])
        result=[]
        for radius in RADII:
            sel=rr<=radius
            codes,counts=np.unique(flags[sel].astype(int),return_counts=True)
            result.append(dict(radiusArcsec=radius,pixels=int(sel.sum()),finitePixels=int(np.isfinite(values[sel]).sum()),
                               dqHistogram={str(k):int(v) for k,v in zip(codes,counts,strict=True)}))
        entry["apertures"]=result
        return entry


def run(folder,download):
    r=rows()
    with ThreadPoolExecutor(max_workers=4) as pool:
        files=list(pool.map(lambda row:acquire(folder,row,download),r))
    groups={}
    for row,(path,record) in zip(r,files,strict=True):
        group=groups.setdefault((row["file_dateobs"],row["hdu_idx"]),{})
        assert row["prod_type"] not in group
        group[row["prod_type"]]=(path,record)
    entries=[]
    for (date,idx),group in sorted(groups.items()):
        image,science=group["image"]
        mask,quality=group["dqmask"]
        entries.append(dict(archiveDateUtc=date,queriedHdu=idx,**inspect(image,mask,science,quality)))
    return dict(schema="BKL046_SMP31_INDEPENDENT_MOSAIC_II_ARCHIVE_CCD_V1",sourceQuerySha256=SIA_SHA,
                instrument="Mosaic II",program="2009B-0523",filter="ha H-alpha c6009",
                candidateObservations=3,
                sameBandpassAsDeMCELSN662=False,spatialReferenceQualified=False,scientificClosure=False,
                detectors=entries)


if __name__=="__main__":
    folder,output=map(Path,sys.argv[1:3])
    data=run(folder,sys.argv[3]=="acquire")
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(data,out,indent=2,allow_nan=False)
        out.write("\n")

