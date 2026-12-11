import csv
from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path
import sys

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS
import numpy as np

MANIFESTS={
    "BKL046-DECam-M20-visite-brevi-v1-input":"46177b1d1369c98bec95923c47ca33f0f51188f1f43cad190829af528e7269ce",
    "BKL046-DECam-M20-visite-50s-v1-input/2014A-0327":"c0c70c7984d256e410a9f32f711ccc948dab136b6fb1d10ade9bd3b582dc06d9",
    "BKL046-DECam-M20-visite-50s-v1-input/2014A-0412":"019de00be42a06b646f1ef418316a8c1c9f4b78f9be0bfda2cfe9a3d74e3f28f",
}


def checked(path,digest):
    with path.open("rb") as stream:
        assert file_digest(stream,"sha256").hexdigest()==digest,path.name
    return path


def by_detector(hdus):
    selected={h.header["DETPOS"]:h for h in hdus[1:]}
    assert len(selected)==len(hdus)-1
    return selected


def group_count(valid, flags):
    return {"saturation":int(valid[flags==256].sum()),"halo":int(valid[flags==4096].sum())}


def examine(sci, mask, grid, flags):
    cover=np.zeros(grid.size,dtype=bool)
    usable=cover.copy()
    guard=cover.copy()
    dq_pixel_values=Counter()
    detector_reports={}
    with fits.open(sci) as hs, fits.open(mask) as hm:
        ph, mh = hs[0].header, hm[0].header
        for key in ("EXPNUM","PROPID","FILTER","EXPTIME","PLVER"):
            assert ph[key]==mh[key], key
        assert ph["PROCTYPE"]==mh["PROCTYPE"]=="InstCal"
        assert ph["PRODTYPE"]=="image" and mh["PRODTYPE"]=="dqmask"
        assert ph["FILTER"].startswith("r DECam SDSS")
        science, masks=by_detector(hs),by_detector(hm)
        assert science.keys()==masks.keys()
        for detector in sorted(science):
            s,m=science[detector],masks[detector]
            assert s.shape==m.shape and s.header["CCDNUM"]==m.header["CCDNUM"]
            sx,sy=WCS(s.header).celestial.world_to_pixel(grid)
            mx,my=WCS(m.header).celestial.world_to_pixel(grid)
            integer_offsets=[]
            for sc, ma in ((sx,mx),(sy,my)):
                shift=ma-sc
                offset=round(float(np.median(shift)))
                assert np.max(np.abs(shift-offset))<=1e-6,(sci.name,detector,shift)
                integer_offsets.append(offset)
            h,w=s.shape
            inside=np.isfinite(sx)&np.isfinite(sy)&(sx>=0)&(sy>=0)&(sx<w-1)&(sy<h-1)&(mx>=0)&(my>=0)&(mx<w-1)&(my<h-1)
            if not inside.any():
                continue
            ix,iy=np.floor(sx[inside]).astype(int),np.floor(sy[inside]).astype(int)
            jx,jy=np.floor(mx[inside]).astype(int),np.floor(my[inside]).astype(int)
            assert np.all(jx-ix==integer_offsets[0]) and np.all(jy-iy==integer_offsets[1])
            padded=(ix>=2)&(iy>=2)&(ix<w-3)&(iy<h-3)&(jx>=2)&(jy>=2)&(jx<w-3)&(jy<h-3)
            core=np.ones(len(ix),dtype=bool)
            for dx in range(-2,4):
                for dy in range(-2,4):
                    xx,yy=np.clip(ix+dx,0,w-1),np.clip(iy+dy,0,h-1)
                    qx,qy=np.clip(jx+dx,0,w-1),np.clip(jy+dy,0,h-1)
                    quality=m.data[qy,qx]
                    good=np.isfinite(s.data[yy,xx])&(quality==0)
                    padded&=good
                    if dx in (0,1) and dy in (0,1):
                        core&=good
                        dq_pixel_values.update(int(v) for v in quality if v!=0)
            assert np.all(~padded|core)
            valid_here=np.zeros(grid.size,dtype=bool)
            valid_here[inside]=core
            detector_reports[detector]=dict(covered=group_count(inside,flags),coreZeroDq=group_count(valid_here,flags),maskMinusScienceOffsetPx=integer_offsets)
            cover[inside]=True
            usable[inside]|=core
            guard[inside]|=padded
        return usable,guard,dict(expnum=ph["EXPNUM"],proposal=ph["PROPID"],exptime=ph["EXPTIME"],plver=ph["PLVER"],
                    date=ph["DATE-OBS"],magzero=ph.get("MAGZERO"),covered=group_count(cover,flags),
                    coreZeroDq=group_count(usable,flags),guardZeroDq=group_count(guard,flags),detectors=detector_reports,
                    rejectedCoreDqOccurrences={str(k):v for k,v in sorted(dq_pixel_values.items())})


def main(root,dest):
    pts=checked(root/"BKL046-M20-DECam-Riscontro-Lacune-ZTF-20261209"/"riscontro.csv",
                "5fc789687412d2b1d3c7006e44e17570291474f827e362e50b8b0c63e175787c")
    with pts.open(newline="") as stream:
        rows=list(csv.DictReader(stream))
    flags=np.array([int(r["ztfCommonDq"]) for r in rows])
    assert (len(rows),sum(flags==256),sum(flags==4096))==(94,40,54)
    grid=SkyCoord([float(r["raDeg"]) for r in rows],[float(r["decDeg"]) for r in rows],unit="deg")
    used, padded, results=[],[],[]
    for leaf,digest in MANIFESTS.items():
        folder=root/leaf
        manifest=json.loads(checked(folder/"acquisizione.json",digest).read_bytes())
        for name,value in sorted(manifest["files"].items()):
            if not name.endswith("-sci.fits"):
                continue
            dq_name=name.replace("-sci.fits","-dq.fits")
            dq=manifest["files"][dq_name]
            basic,guard,observed=examine(checked(folder/name,value["sha256"]),checked(folder/dq_name,dq["sha256"]),grid,flags)
            results.append(dict(**observed,scienceSha256=value["sha256"],maskSha256=dq["sha256"]))
            used.append(basic)
            padded.append(guard)
    assert len(results)==len({r["expnum"] for r in results})==9
    raw_ids={177762,320383,320505}
    exact=[r for r in results if r["expnum"] in raw_ids]
    exact_pins=[padded[i] for i,r in enumerate(results) if r["expnum"] in raw_ids]
    dates=sorted({r["date"][:10] for r in results})
    date_hits=[np.logical_or.reduce([padded[i] for i,r in enumerate(results) if r["date"].startswith(day)]) for day in dates]
    report=dict(schema="BKL046_M20_DECAM_INSTCAL_ZTF_GAP_DQ_V1",groups=group_count(np.ones(94,dtype=bool),flags),
                exposures=results,dates=dates,exactRawExposureMatches=[r["expnum"] for r in exact],
                exactRawAnyGuard=group_count(np.logical_or.reduce(exact_pins),flags),
                anyCore=group_count(np.logical_or.reduce(used),flags),
                anyGuard=group_count(np.logical_or.reduce(padded),flags),
                atLeastTwoGuard=group_count(np.asarray(padded).sum(axis=0)>=2,flags),
                atLeastTwoNightsGuard=group_count(np.asarray(date_hits).sum(axis=0)>=2,flags),
                photometricTransferQualified=False, nativeExecutions=0, scientificClosures=0)
    with dest.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2,sort_keys=True,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main(*(Path(v) for v in sys.argv[1:]))
