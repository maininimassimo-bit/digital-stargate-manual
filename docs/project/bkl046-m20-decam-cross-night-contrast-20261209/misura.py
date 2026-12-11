from collections import defaultdict
import csv
from hashlib import file_digest
from itertools import combinations
import json
from pathlib import Path
import runpy
import sys

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS
import astropy.units as u
import numpy as np


def pinned(path, expected):
    with path.open("rb") as stream:
        assert file_digest(stream,"sha256").hexdigest()==expected,path.name
    return path


def samplers(sci,dq,grid,by_detector):
    output={}
    with fits.open(sci) as hs, fits.open(dq) as hm:
        sh,mh=hs[0].header,hm[0].header
        for key in ("EXPNUM","PROPID","FILTER","EXPTIME","PLVER"):
            assert sh[key]==mh[key], key
        assert sh["PROCTYPE"]==mh["PROCTYPE"]=="InstCal"
        assert sh["PRODTYPE"]=="image" and mh["PRODTYPE"]=="dqmask"
        assert sh["FILTER"].startswith("r DECam SDSS") and sh["BUNIT"].lower()=="adu"
        science,masks=by_detector(hs),by_detector(hm)
        assert science.keys()==masks.keys()
        for det,s in sorted(science.items()):
            m=masks[det]
            assert s.shape==m.shape and s.header["CCDNUM"]==m.header["CCDNUM"]
            sx,sy=WCS(s.header).celestial.world_to_pixel(grid)
            mx,my=WCS(m.header).celestial.world_to_pixel(grid)
            for sc,ma in ((sx,mx),(sy,my)):
                shift=ma-sc
                offset=round(float(np.median(shift)))
                assert np.max(np.abs(shift-offset))<=1e-6
            h,w=s.shape
            inside=(sx>=0)&(sy>=0)&(mx>=0)&(my>=0)&(sx<w-1)&(sy<h-1)&(mx<w-1)&(my<h-1)
            if not inside.any():
                continue
            a,b,c,d=(v[inside] for v in (sx,sy,mx,my))
            ix,iy,jx,jy=(np.floor(v).astype(int) for v in (a,b,c,d))
            assert np.ptp(jx-ix)==0 and np.ptp(jy-iy)==0
            tx,ty=a-ix,b-iy
            valid=np.ones(len(ix),dtype=bool)
            values=np.zeros(len(ix))
            for dx,dy in ((0,0),(0,1),(1,0),(1,1)):
                v=s.data[iy+dy,ix+dx]
                valid &= np.isfinite(v)&(m.data[jy+dy,jx+dx]==0)
                values += v*(tx if dx else 1-tx)*(ty if dy else 1-ty)
            sample=np.full(grid.shape,np.nan)
            sample[inside]=np.where(valid,values,np.nan)
            for index in range(len(grid)):
                row=sample[index]
                if not np.isfinite(row[:9]).all():
                    continue
                count=int(np.isfinite(row).sum())
                if index not in output or count>output[index][0]:
                    output[index]=(count,det,row.copy())
        scale=10**(0.4*(30-float(sh["MAGZERO"])))
        assert np.isfinite(scale) and scale>0
        return dict(exp=int(sh["EXPNUM"]),night=sh["DATE-OBS"][:10],scale=scale,samples=output)


def summarize(rows, flags, size, min_quadrant, min_radius, radius_count):
    events=defaultdict(list)
    for a,b in combinations(sorted(rows,key=lambda r:(r["night"],r["exp"])),2):
        if a["night"]==b["night"]:
            continue
        for index in sorted(a["samples"].keys() & b["samples"].keys()):
            _,ad,av=a["samples"][index]
            _,bd,bv=b["samples"][index]
            common=(np.isfinite(av)&np.isfinite(bv))[9:]
            assert common.size==size*radius_count
            if (np.any(common.reshape(radius_count,4,size//4).sum(axis=2)<min_quadrant)
                    or np.any(common.reshape(radius_count,size).sum(axis=1)<min_radius)):
                continue
            x=float((np.median(av[:9])-np.median(av[9:][common]))*a["scale"])
            y=float((np.median(bv[:9])-np.median(bv[9:][common]))*b["scale"])
            events[index].append(dict(first=a["exp"],second=b["exp"],firstCCD=ad,secondCCD=bd,
                                      sharedRing=int(common.sum()),firstContrast=x,secondContrast=y))
    def quantile(values):
        return None if not values else [float(x) for x in np.quantile(values,[0.5,0.9])]
    result={}
    for flag in (256,4096):
        group=[group for index,group in events.items() if flags[index]==flag]
        absolute=[]
        relative=[]
        disagreement=[]
        for group_rows in group:
            absolute.append(float(np.median([abs(r["firstContrast"]-r["secondContrast"]) for r in group_rows])))
            candidates=[(r["firstContrast"],r["secondContrast"]) for r in group_rows]
            rel=[2*abs(x-y)/(abs(x)+abs(y)) for x,y in candidates if abs(x)+abs(y)>0]
            if rel: relative.append(float(np.median(rel)))
            disagreement.append(any(x*y<0 for x,y in candidates))
        result[str(flag)]=dict(totalPoints=int((flags==flag).sum()),pointsWithPair=len(group),
                               crossNightPairs=sum(map(len,group)),absoluteDifferenceMedianP90=quantile(absolute),
                               symmetricFractionalDifferenceMedianP90=quantile(relative),
                               pointsWithAnySignDisagreement=sum(disagreement))
    return result,events


def main(root, protocol_file, result_path):
    protocol=json.loads(protocol_file.read_bytes())
    assert protocol["coreSamplesRequired"]==9 and protocol["minimumDifferentNightPairsPerPoint"]==1
    verify=pinned(root/"BKL046-M20-DECam-InstCal-Lacune-20261209"/"verifica.py",
                  "0c783ad435ccae8d8c23174f9314a7f47624694217865564b1ab4a2fbba8d3e5")
    helpers=runpy.run_path(str(verify))
    source=pinned(root/"BKL046-M20-DECam-Riscontro-Lacune-ZTF-20261209"/"riscontro.csv",
                  "5fc789687412d2b1d3c7006e44e17570291474f827e362e50b8b0c63e175787c")
    with source.open(newline="") as stream:
        data=list(csv.DictReader(stream))
    centers=SkyCoord([float(r["raDeg"]) for r in data],[float(r["decDeg"]) for r in data],unit="deg")
    flags=np.array([int(r["ztfCommonDq"]) for r in data])
    assert (len(data),sum(flags==256),sum(flags==4096))==(94,40,54)
    a,b=np.meshgrid(*[protocol["coreOffsetsArcsec"]]*2)
    size=protocol["anglesPerRadius"]
    theta=2*np.pi*np.arange(size)/size
    radii=protocol["annulusRadiiArcsec"]
    x=np.concatenate([a.ravel(),*[r*np.cos(theta) for r in radii]])
    y=np.concatenate([b.ravel(),*[r*np.sin(theta) for r in radii]])
    grid=centers[:,None].spherical_offsets_by(x[None,:]*u.arcsec,y[None,:]*u.arcsec)
    observations=[]
    for leaf,digest in helpers["MANIFESTS"].items():
        folder=root/leaf
        manifest=json.loads(pinned(folder/"acquisizione.json",digest).read_bytes())
        for name,value in sorted(manifest["files"].items()):
            if not name.endswith("-sci.fits"):
                continue
            dq_name=name.replace("-sci.fits","-dq.fits")
            observations.append(samplers(pinned(folder/name,value["sha256"]),
                 pinned(folder/dq_name,manifest["files"][dq_name]["sha256"]),grid,helpers["by_detector"]))
    assert len({r["exp"] for r in observations})==len(observations)==9
    groups,events=summarize(observations,flags,size,protocol["minCommonPerQuadrantOnEachRadius"],
                            protocol["minCommonPerRadius"],len(radii))
    report=dict(schema="BKL046_M20_DECAM_CONTRAST_RESULT_V1",groups=groups,
                perPoint={data[i]["gridIndex"]:{"ztfFlag":int(flags[i]),"pairs":rows} for i,rows in events.items()},
                nativeExecutions=0,photometricTransferQualified=False,scientificClosures=0)
    with result_path.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,allow_nan=False,indent=2)
        out.write("\n")


if __name__=="__main__":
    main(*(Path(v) for v in sys.argv[1:]))
