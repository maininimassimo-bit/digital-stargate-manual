import csv
from hashlib import file_digest
import json
from pathlib import Path
import runpy
import sys

import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits
import astropy.units as u
from astropy.wcs import WCS


def check(path, expected):
    with path.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError(f"Hash mismatch {path.name}")
    return path


def raw_status(path, sky, section, within):
    with fits.open(path) as hdus:
        h, data = hdus[0].header, hdus[0].data
        x,y = WCS(h,naxis=2).celestial.world_to_pixel(sky)
        valid = np.isfinite(x) & np.isfinite(y)
        ix = np.floor(np.where(valid,x,-10)).astype(int)
        iy = np.floor(np.where(valid,y,-10)).astype(int)
        rect = section(h["DATASEC"])
        amps = [(section(h[f"DATASEC{a}"]),float(h[f"SATURAT{a}"])) for a in "AB"]
        height, width = data.shape
        def neighborhood(offsets):
            covered=valid.copy()
            below=valid.copy()
            for dx,dy in offsets:
                xx,yy=ix+dx,iy+dy
                inside=(xx>=0)&(yy>=0)&(xx<width)&(yy<height)
                in_data=inside & within(xx,yy,rect)
                first,second=[inside & within(xx,yy,r) for r,_ in amps]
                assert np.array_equal(first|second,in_data) and not (first&second).any()
                values=data[np.clip(yy,0,height-1),np.clip(xx,0,width-1)]
                acceptable=(first&(values<amps[0][1]))|(second&(values<amps[1][1]))
                covered &= in_data
                below &= in_data & np.isfinite(values) & acceptable
            return covered, below
        inside,core=neighborhood((a,b) for a in (0,1) for b in (0,1))
        _,padded=neighborhood((a,b) for a in range(-2,4) for b in range(-2,4))
        return inside,core,padded,dict(exptime=float(h["EXPTIME"]),detector=h["DETPOS"],
                                    amplifierRawSaturation=[limit for _,limit in amps])


def main(root, decam, json_out, csv_out):
    may=root/"BKL046-M20-ZTF-Verifica-Identita-Celeste-20261209"
    june=root/"BKL046-M20-ZTF-Epoche-Indipendenti-20261209"
    july=root/"BKL046-M20-ZTF-Lacune-DQ-20261209"
    analyzer=check(july/"confronta-dq.py","a14e7bc132ec312e37cfdf3b1a4bd7270c7dfdff683f3d290dd6be64a9dc6e0d")
    analyze=runpy.run_path(str(analyzer))["analyze"]
    prior=json.loads(check(july/"riscontro.json","647aa32fb46d171e8d1005be4bb8f4b095aa60a534a81e67613b6f2f6d49f41d").read_bytes())
    epoch_paths=(
        (may/"1800-20250509-sci-retry.fits",may/"1800-ztf_20250509371586_001324_zr_c03_o_q1_mskimg.fits"),
        (june/"retry-1200-20250606-sci.fits",june/"1100-ztf_20250606328808_001324_zr_c03_o_q1_mskimg.fits"),
        (july/"1200-ztf_20250716273877_000282_zr_c11_o_q2_sciimg.fits",july/"retry-1800-20250716-msk.fits")
    )
    center=SkyCoord(270.675,-22.971666666666668,unit="deg")
    axis=np.linspace(-450,450,129)
    x,y=np.meshgrid(axis,axis)
    grid=center.spherical_offsets_by(x.ravel()*u.arcsec,y.ravel()*u.arcsec)
    valid,flags=[],[]
    for info,(s,m) in zip(prior["exposures"],epoch_paths,strict=True):
        ok,dq,_=analyze(check(s,info["scienceSha256"]),check(m,info["maskSha256"]),grid,
                        info["field"],info["ccd"],info["quadrant"])
        valid.append(ok)
        flags.append(dq)
    residual=~np.logical_or.reduce(valid)
    indexes=np.flatnonzero(residual)
    coord=grid[residual]
    dq=np.array(flags)[:,residual]
    saturated=np.all(dq==256,axis=0)
    halo=np.all(dq==4096,axis=0)
    assert (len(indexes),int(saturated.sum()),int(halo.sum()))==(94,40,54)
    support=runpy.run_path(str(check(may/"supporto-centro.py","2cd9538efae863a77cbfc8e020bb0517a92ba24616051e969f332b7898ff564e")))
    protocol_sha="88730145888136d74efac59c90e12468c553206b274222677a1b426c43ed9e5c"
    protocol=json.loads(check(decam/"protocollo.json",protocol_sha).read_bytes())
    groups={"saturation":saturated, "brightHalo":halo}

    def counts(values):
        return {key:int((values & members).sum()) for key,members in groups.items()}

    views=[]
    states={}
    usable=[]
    guard=[]
    for row in protocol["inputs"]:
        if row["fullRoot"]!="new":
            continue
        name=row["full"]
        inside,core,padded,metadata=raw_status(check(decam/name,row["fullSha256"]),coord,
                                               support["section"],support["within"])
        states[name]=np.where(padded,"PADDED_RAW",np.where(core,"CORE_RAW",np.where(inside,"RAW_REJECTED","OUTSIDE_DATASEC")))
        usable.append(core)
        guard.append(padded)
        views.append(dict(file=name,sha256=row["fullSha256"],**metadata,inside=counts(inside),
                          core=counts(core),padded=counts(padded)))
    assert len(views)==3
    report=dict(schema="BKL046_M20_ZTF_DECAM_SHORT_RAW_TRANSFER_V1",groups=counts(np.ones(94,dtype=bool)),views=views,
                atLeastOneCore=counts(np.logical_or.reduce(usable)),atLeastOnePadded=counts(np.logical_or.reduce(guard)),
                atLeastTwoPadded=counts(np.asarray(guard).sum(axis=0)>=2),
                calibratedOrHaloFreeQualified=False,nativeExecutions=0,scientificClosures=0)
    with json_out.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,allow_nan=False,indent=2)
        out.write("\n")
    with csv_out.open("x",encoding="utf-8",newline="") as out:
        w=csv.writer(out,lineterminator="\n")
        w.writerow(["gridIndex","raDeg","decDeg","ztfCommonDq",*states])
        for i,k in enumerate(indexes):
            w.writerow([k,f"{coord[i].ra.deg:.12f}",f"{coord[i].dec.deg:.12f}",dq[0,i],*(v[i] for v in states.values())])


if __name__=="__main__":
    main(*(Path(v) for v in sys.argv[1:]))
