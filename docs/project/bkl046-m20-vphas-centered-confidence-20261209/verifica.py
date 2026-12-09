import csv
from hashlib import file_digest
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS
import astropy.units as u
import numpy as np


LINK_PINS={
    "ha":"efba3a41ca60cefaF9c5f1307ef6efe447e26c3e6e9d9cd526cb18ad93849f9b".lower(),
    "r":"0a4b68e33ae1ef59c545f0c98c08eda167a480ad2339bdd7737077d1ab7d5acf",
}
CUT_PINS={
    "ha":"866efcbcba23e1d64eaee644152ea8c7312f1f11834ef940d71c2c0c5e24cd70",
    "r":"afc855c5beb2978adc88f994cd494a90708e5b090f52871841fc38aea68f820c",
}
THRESHOLDS=(1,90,100)


def checked(path,expected):
    with path.open("rb") as stream:
        assert file_digest(stream,"sha256").hexdigest()==expected,path.name
    return path


def association(xml,science,weight):
    values=[]
    for row in ET.parse(xml).getroot().iter():
        if row.tag.split("}")[-1]=="TR":
            v=[child.text for child in row]
            if "ANCILLARY.WEIGHTMAP" in v and "#auxiliary" in v:
                values.append(v)
    assert len(values)==1
    row=values[0]
    assert row[0]=="ivo://eso.org/ID?"+science["pid"] and row[1]==weight["url"]
    assert int(row[7])==weight["bytes"]


def sample(science,weight,cut,sky,sp,wp,band):
    results={}
    for key,grid in sky.items():
        results[key]=dict(det=np.zeros(grid.size,dtype=np.int16),confidence=np.full((grid.size,4),-1,dtype=np.int16),
                          pixel=np.full((grid.size,2),-1,dtype=np.int16),valid=np.zeros(grid.size,dtype=bool))
    geometry={}
    shifts={}
    with fits.open(science,memmap=True) as hs, fits.open(weight,memmap=True) as hw, fits.open(cut,memmap=True) as hc:
        h,w,c=hs[0].header,hw[0].header,hc[0].header
        assert h["ARCFILE"]==c["ARCFILE"]==sp["pid"]+".fits.fz"
        assert w["ARCFILE"]==wp["pid"]+".fits.fz"
        assert h["DATE-OBS"]==c["DATE-OBS"] and h["FILTER"]==c["FILTER"]==band
        assert len(hs)==len(hw)==33 and set(hdu.name for hdu in hs)==set(hdu.name for hdu in hw)
        for crop in hc[1:]:
            det=crop.name
            chip=int(det.split("#")[-1])
            s,m=hs[det],hw[det]
            assert s.shape==m.shape==(4100,2048)
            h,w=crop.shape
            sw,cw=WCS(s.header).celestial,WCS(crop.header).celestial
            for key,grid in sky.items():
                cx,cy=cw.world_to_pixel(grid)
                sx,sy=sw.world_to_pixel(grid)
                inside=np.isfinite(cx)&np.isfinite(cy)&(cx>=0)&(cy>=0)&(cx<w-1)&(cy<h-1)
                if not inside.any():
                    continue
                dx,dy=(int(round(np.median((a-b)[inside]))) for a,b in ((sx,cx),(sy,cy)))
                assert np.max(np.abs(sx[inside]-cx[inside]-dx))<1e-6 and np.max(np.abs(sy[inside]-cy[inside]-dy))<1e-6
                if det in shifts:
                    assert shifts[det]==[dx,dy]
                shifts[det]=[dx,dy]
                ix,iy=np.floor(cx[inside]).astype(int),np.floor(cy[inside]).astype(int)
                jx,jy=ix+dx,iy+dy
                assert (jx>=0).all() and (jy>=0).all() and (jx<2047).all() and (jy<4099).all()
                assert np.array_equal(np.floor(sx[inside]).astype(int),jx)
                assert np.array_equal(np.floor(sy[inside]).astype(int),jy)
                good=np.ones(len(ix),dtype=bool)
                conf=[]
                for offx,offy in ((0,0),(0,1),(1,0),(1,1)):
                    from_cut=crop.data[iy+offy,ix+offx]
                    from_orig=s.data[jy+offy,jx+offx]
                    assert np.array_equal(from_cut,from_orig,equal_nan=True),(det,key)
                    good&=np.isfinite(from_cut)
                    quality=m.data[jy+offy,jx+offx]
                    assert quality.dtype.kind in "iu" and np.all((quality>=0)&(quality<=32767)),(det,key)
                    conf.append(quality)
                target=results[key]
                assert not target["det"][inside].any(),(det,key)
                target["det"][inside]=chip
                target["valid"][inside]=good
                target["pixel"][inside]=np.column_stack((jx,jy))
                target["confidence"][inside]=np.column_stack(conf)
                geometry.setdefault(det,{})[key]=int(inside.sum())
        return results,dict(fullMinusCutOffsetPixels=shifts,detectorSamples=geometry)


def get_grids(root):
    file=root/"BKL046-M20-DECam-Riscontro-Lacune-ZTF-20261209"/"riscontro.csv"
    with checked(file,"5fc789687412d2b1d3c7006e44e17570291474f827e362e50b8b0c63e175787c").open(newline="") as stream:
        rows=list(csv.DictReader(stream))
    center=SkyCoord(270.675,-22.971666666666668,unit="deg")
    axis=np.linspace(-450,450,129)
    x,y=np.meshgrid(axis,axis)
    sky=dict(field=center.spherical_offsets_by(x.ravel()*u.arcsec,y.ravel()*u.arcsec),center=SkyCoord([center]))
    for flag,label in (("256","ztfSaturation"),("4096","ztfHalo")):
        selected=[(float(row["raDeg"]),float(row["decDeg"])) for row in rows if row["ztfCommonDq"]==flag]
        ra,dec=zip(*selected)
        sky[label]=SkyCoord(list(ra),list(dec),unit="deg")
    return sky


def main(work,root,out,csv_out):
    source=root/"BKL046-M20-VPHAS-Centro-Catalografico-20261209"
    manifest=checked(work/"acquisizione.json","33dc5b32c1676e69a8afdfe0bae9d94a3fe01f6bb4b8d5819fdc3918882f520b")
    archives={row["role"]:row for row in json.loads(manifest.read_bytes())}
    assert set(archives)=={r+k for r in ("ha","r") for k in ("Science","Weight")}
    by_role={}
    grids=get_grids(root)
    geometry={}
    for role,band in (("ha","NB_659"),("r","r_SDSS")):
        sci,weight=(archives[role+kind] for kind in ("Science","Weight"))
        association(checked(source/f"{role}-datalink.xml",LINK_PINS[role]),sci,weight)
        by_role[role],geometry[role]=sample(checked(work/sci["file"],sci["sha256"]),
                 checked(work/weight["file"],weight["sha256"]),checked(source/f"{role}.fits",CUT_PINS[role]),
                 grids,sci,weight,band)
    grouped={}
    with csv_out.open("x",encoding="utf-8",newline="") as stream:
        writer=csv.writer(stream,lineterminator="\n")
        writer.writerow(["group","gridIndex","raDeg","decDeg"]+[f"{role}_{key}" for role in ("ha","r") for key in
                        ("CCD","x","y","fourFinite","conf00","conf01","conf10","conf11")])
        for key,grid in grids.items():
            a,b=(by_role[role][key] for role in ("ha","r"))
            both=a["valid"]&b["valid"]
            minimum=np.minimum(a["confidence"].min(axis=1),b["confidence"].min(axis=1))
            grouped[key]=dict(samples=grid.size,pairFinite=int(both.sum()),
                              maximumNativeConfidence={role:int(arm["confidence"].max()) for role,arm in (("ha",a),("r",b))},
                              pairWithFourNeighborsAtThreshold={str(t):int((both&(minimum>=t)).sum()) for t in THRESHOLDS})
            for index in range(grid.size):
                row=[key,index,f"{grid[index].ra.deg:.12f}",f"{grid[index].dec.deg:.12f}"]
                for arm in (a,b):
                    row.extend([arm["det"][index],*arm["pixel"][index],int(arm["valid"][index]),*arm["confidence"][index]])
                writer.writerow(row)
    assert {key:r["pairFinite"] for key,r in grouped.items()}==dict(field=15724,center=1,ztfSaturation=36,ztfHalo=54)
    report=dict(schema="BKL046_M20_VPHAS_TRIFID_CONFIDENCE_V1",groups=grouped,geometry=geometry,
                pixelMatchesRequired=True, confidenceIsVariance=False,photometricReferenceQualified=False,
                nativeExecutions=0,scientificClosures=0)
    with out.open("x",encoding="utf-8",newline="\n") as stream:
        json.dump(report,stream,indent=2,sort_keys=True,allow_nan=False)
        stream.write("\n")


if __name__=="__main__":
    main(*(Path(v) for v in sys.argv[1:]))
