import csv
from hashlib import file_digest,sha256
import gzip
import io
import json
from pathlib import Path
import sys

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS
import numpy as np


SOURCE_MANIFESTS={
    "BKL046-M20-VPHAS-Confidenza-Centro-20261209":"33dc5b32c1676e69a8afdfe0bae9d94a3fe01f6bb4b8d5819fdc3918882f520b",
    "BKL046-M20-VPHAS-i-Centro-Catalografico-20261209":"92b9eb735f576ba77ad36699931bd26549b1fa1c145b3e8c3036623fae167848",
}
FWHM_PER_SIGMA=2*np.sqrt(2*np.log(2))


def pinned(path,want):
    with path.open("rb") as stream:
        assert file_digest(stream,"sha256").hexdigest()==want,path.name
    return path


def sources(root):
    paths={}
    manifest={}
    for leaf, expected in SOURCE_MANIFESTS.items():
        folder=root/leaf
        records=json.loads(pinned(folder/"acquisizione.json",expected).read_bytes())
        for row in records:
            role=row["role"]
            if role.endswith(("Science","Weight")):
                assert role not in paths
                p=folder/row["file"]
                assert p.stat().st_size==row["bytes"]
                paths[role]=pinned(p,row["sha256"])
                manifest[role]=row
    assert set(paths)=={band+kind for band in ("ha","r","i") for kind in ("Science","Weight")}
    return paths,manifest


def kernel_measure(sci,quality,index,band,policy,coords,op):
    x,y=op.world_to_pixel(coords)
    ix,iy=np.floor(x).astype(int),np.floor(y).astype(int)
    assert np.array_equal(ix,np.array([int(r["x"]) for r in index]))
    assert np.array_equal(iy,np.array([int(r["y"]) for r in index]))
    pixel=op.pixel_to_world(x,y)
    ux=pixel.separation(op.pixel_to_world(x+1,y)).arcsec
    uy=pixel.separation(op.pixel_to_world(x,y+1)).arcsec
    in_fwhm=float(band)
    assert np.all((ux>.19)&(ux<.23)&(uy>.19)&(uy<.23)) and 2<in_fwhm<4
    h,w=sci.shape
    limits={}
    for target in policy["targetFwhmArcsec"]:
        sx=np.sqrt((target/ux)**2-in_fwhm**2)/FWHM_PER_SIGMA
        sy=np.sqrt((target/uy)**2-in_fwhm**2)/FWHM_PER_SIGMA
        radius=np.ceil(policy["truncatedAtSigma"]*np.maximum(sx,sy)).astype(int)
        assert np.isfinite(sx).all() and np.isfinite(sy).all()
        allowed=(ix-radius>=0)&(iy-radius>=0)&(ix+radius+1<w)&(iy+radius+1<h)
        valid=np.full(len(ix),False)
        conf=np.full(len(ix),-1,dtype=int)
        value=np.full(len(ix),np.nan)
        for r in np.unique(radius[allowed]):
            group=np.flatnonzero(allowed&(radius==r))
            delta=np.arange(-r,r+2)
            for start in range(0,len(group),64):
                ns=group[start:start+64]
                xx=ix[ns,None]+delta
                yy=iy[ns,None]+delta
                block=sci[yy[:,:,None],xx[:,None,:]]
                mask=quality[yy[:,:,None],xx[:,None,:]]
                assert mask.dtype.kind in "iu" and np.all(mask>=0)
                weightsx=np.exp(-0.5*((xx-x[ns,None])/sx[ns,None])**2)
                weightsy=np.exp(-0.5*((yy-y[ns,None])/sy[ns,None])**2)
                weights=weightsy[:,:,None]*weightsx[:,None,:]
                ok=np.isfinite(block).all(axis=(1,2))
                valid[ns]=ok
                conf[ns]=mask.min(axis=(1,2))
                value[ns]=np.where(ok,(block*weights).sum(axis=(1,2))/weights.sum(axis=(1,2)),np.nan)
        limits[str(target)]=(valid,conf,value,dict(radiusRangePx=[int(radius.min()),int(radius.max())],
            inputFwhmArcsecRange=[float(min(ux.min(),uy.min())*in_fwhm),float(max(ux.max(),uy.max())*in_fwhm)],
            eligibleStencilCount=int(allowed.sum())))
    return limits


def load_table(path):
    with gzip.open(path,"rt",newline="") as stream:
        result=list(csv.DictReader(stream))
    assert len(result)==16736
    return result


def normalized(ab,cols):
    return [dict(group=r["group"],gridIndex=r["gridIndex"],**{x:r[cols+x] for x in
           ("CCD","x","y","fourFinite","conf00","conf01","conf10","conf11")}) for r in ab]


def main(root,work,out,table):
    policy=json.loads((work/"protocollo.json").read_bytes())
    ab=root/"BKL046-M20-VPHAS-Confidenza-Centro-20261209"
    infrared=root/"BKL046-M20-VPHAS-i-Centro-Catalografico-20261209"
    a=load_table(pinned(ab/"campioni.csv.gz","748873203cd7a2a0e2c4a33c8b715e63549ddba96149115a0b4369e0bf75556a"))
    infrared_rows=load_table(pinned(infrared/"riscontro.csv.gz","5e27a2cb7e931d6e0a60b03085f2529df2ebe1da55c1930f60ca09bc16f966f7"))
    for j,k in zip(a,infrared_rows,strict=True):
        assert (j["group"],j["gridIndex"])==(k["group"],k["gridIndex"])
        k["CCD"]=k["ccd"]
    tables={"ha":normalized(a,"ha_"),"r":normalized(a,"r_"),"i":infrared_rows}
    sky=SkyCoord([float(r["raDeg"]) for r in a],[float(r["decDeg"]) for r in a],unit="deg")
    paths,manifest=sources(root)
    group_names=np.asarray([r["group"] for r in a])
    bands={}
    headers={}
    for role,rows in tables.items():
        det=np.asarray([int(r["CCD"]) for r in rows])
        initial=np.asarray([r["fourFinite"]=="1" for r in rows])
        assert np.all(det[initial]>0)
        strands={str(t):dict(valid=np.zeros(len(rows),dtype=bool),confidence=np.full(len(rows),-1,dtype=int),
                              value=np.full(len(rows),np.nan)) for t in policy["targetFwhmArcsec"]}
        headers[role]={}
        with fits.open(paths[role+"Science"],memmap=True) as hs, fits.open(paths[role+"Weight"],memmap=True) as hm:
            assert hs[0].header["ARCFILE"]==manifest[role+"Science"]["pid"]+".fits.fz"
            assert hm[0].header["ARCFILE"]==manifest[role+"Weight"]["pid"]+".fits.fz"
            for c in sorted(set(det[initial])):
                label=f"ESO_CCD_#{c}"
                selected=np.flatnonzero((det==c)&initial)
                science,weight=hs[label],hm[label]
                assert science.shape==weight.shape==(4100,2048)
                outcomes=kernel_measure(science.data,weight.data,[rows[k] for k in selected],science.header["SEEING"],
                                        policy,sky[selected],WCS(science.header).celestial)
                headers[role][label]={}
                for key,(valid,conf,value,info) in outcomes.items():
                    headers[role][label][key]=info
                    strands[key]["valid"][selected]=valid
                    strands[key]["confidence"][selected]=conf
                    strands[key]["value"][selected]=value
        prior=np.asarray([min(int(row[field]) for field in ("conf00","conf01","conf10","conf11")) if row["fourFinite"]=="1" else -1
                          for row in rows])
        for strand in strands.values():
            assert np.all(strand["confidence"]<=prior)
        bands[role]=strands
    controlled={}
    for target in (str(t) for t in policy["targetFwhmArcsec"]):
        controlled[target]={}
        for threshold in policy["confidenceThresholds"]:
            arm={r:v[target]["valid"]&(v[target]["confidence"]>=threshold) for r,v in bands.items()}
            triple=np.logical_and.reduce(list(arm.values()))
            controlled[target][str(threshold)]={name:dict(samples=int((group_names==name).sum()),
                triple=int((triple&(group_names==name)).sum()),perBand={r:int((mask&(group_names==name)).sum()) for r,mask in arm.items()})
                for name in sorted(set(group_names))}
    buf=io.StringIO(newline="")
    writer=csv.writer(buf,lineterminator="\n")
    writer.writerow(["group","gridIndex","target","haValue","rValue","iValue","haMin","rMin","iMin"])
    for target in (str(t) for t in policy["targetFwhmArcsec"]):
        for j,row in enumerate(a):
            attrs=[bands[role][target] for role in ("ha","r","i")]
            writer.writerow([row["group"],row["gridIndex"],target,
                             *[float(z["value"][j]) if z["valid"][j] else "" for z in attrs],
                             *[int(z["confidence"][j]) for z in attrs]])
    data=gzip.compress(buf.getvalue().encode(),compresslevel=9,mtime=0)
    with table.open("xb") as stream:
        stream.write(data)
    report=dict(schema="BKL046_M20_THREE_BAND_NOMINAL_PSF_SUPPORT_V1",geometry=headers,support=controlled,
                samplesGzipSha256=sha256(data).hexdigest(),jointPsfMeasured=False,nativeExecutions=0,scientificClosures=0)
    with out.open("x",encoding="utf-8",newline="\n") as stream:
        json.dump(report,stream,indent=2,sort_keys=True,allow_nan=False)
        stream.write("\n")


if __name__=="__main__":
    main(*(Path(v) for v in sys.argv[1:]))
