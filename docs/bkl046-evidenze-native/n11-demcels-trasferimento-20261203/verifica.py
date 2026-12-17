from hashlib import sha256
import json
from pathlib import Path
import sys


def pinned(path,digest):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(f"Different source {path.name}")
    return raw


def main():
    directory,runtime,support,archive=map(Path,sys.argv[1:])
    sys.path.insert(0,str(runtime))
    sys.path.append(str(support))
    import numpy as np
    from astropy.coordinates import SkyCoord
    from astropy import units as u
    from astropy.io import fits
    from astropy.wcs import WCS

    proto=json.loads(pinned(directory/"protocollo.json","d8433d4dc4daf57563568ea737699c83095698f3894040075785d09b80a7de31"))
    images=json.loads(pinned(directory/"acquisizione.json","3961adb4f36fed41bcee6328b2e2eaafa1c44d5ba02f460bad2393cef19c0531"))
    training=archive/"BKL046-30Dor-DeMCELS-scala-continuo-20261203"/"riscontro.json"
    frozen=json.loads(pinned(training,"5fe4dee66f99cf5046ee4b4d3334a9624725c483f46b7ff331ac984c7a0b1b52"))
    scales=np.asarray([r["rSlope"] for r in frozen["rows"] if r["model"]=="r+offset"])
    if len(scales)!=352:
        raise ValueError("Coefficient count differs")
    gaiapins=json.loads((directory/"gaia.json").read_bytes())
    axis=np.arange(-8,8.125,.25)
    x,y=[v.ravel() for v in np.meshgrid(axis,axis)]
    radius=np.hypot(x,y)
    ring=(radius>=6)&(radius<=8)
    steps=[]
    headers=[]
    for field,(ra,dec) in proto["centers"].items():
        center=SkyCoord(ra=ra*u.deg,dec=dec*u.deg)
        sky=SkyCoord(lon=x*u.arcsec,lat=y*u.arcsec,frame=center.skyoffset_frame()).icrs
        pin=gaiapins[field]
        if pin["rows"]<1:
            raise ValueError("No stars in Gaia validation scope")
        stars=json.loads(pinned(directory/pin["file"],pin["sha256"]))["data"]
        near=SkyCoord(ra=[r["ra"] for r in stars]*u.deg,dec=[r["dec"] for r in stars]*u.deg)
        clear=sky.match_to_catalog_sky(near)[1].arcsec>=.8
        values={}
        for record in images:
            if record["field"]!=field:
                continue
            path=directory/record["filename"]
            if path.stat().st_size!=record["bytes"]:
                raise ValueError("Different image size")
            pinned(path,record["sha256"])
            with fits.open(path,memmap=True) as hdus:
                im=hdus[0]
                header={k:im.header.get(k) for k in ("FILTER","BUNIT","EXPTIME","MAGZERO","PHOTZP","GAIN","SEEING")}
                wanted="r " if record["kind"].startswith("r.") else "N662 "
                if not str(header["FILTER"]).startswith(wanted):
                    raise ValueError("Different filter")
                headers.append(dict(file=record["filename"],header=header))
                xx,yy=WCS(im.header).celestial.world_to_pixel(sky)
                finite=np.isfinite(xx)&np.isfinite(yy)
                ix=np.rint(np.where(finite,xx,-1)).astype(int)
                iy=np.rint(np.where(finite,yy,-1)).astype(int)
                data=np.full(len(sky),np.nan)
                ids=np.flatnonzero(finite&(ix>=0)&(iy>=0)&(ix<im.shape[1])&(iy<im.shape[0]))
                data[ids]=im.data[iy[ids],ix[ids]]
                values.setdefault(record["tile"],{})[record["kind"]]=data
        for tile,modes in sorted(values.items()):
            common=clear&np.logical_and.reduce([np.isfinite(value) for value in modes.values()])
            for width in proto["apertureRadiiArcsec"]:
                aperture=radius<=width
                a,b=common&aperture,common&ring
                fractions=[float(a.sum()/aperture.sum()),float(b.sum()/ring.sum())]
                row=dict(field=field,tile=tile,radius=width,support=fractions,passes=min(fractions)>=.5)
                if row["passes"]:
                    score=lambda v:float(np.mean(v[a])-np.median(v[b]))
                    published=score(modes["ha_sub_r"])
                    row.update(published=published,narrow=score(modes["N662.t030"]),branches={})
                    for r in ("r.t008","r.t060"):
                        pred=np.asarray([score(modes["N662.t030"]-scale*modes[r]) for scale in scales])
                        row["branches"][r]=dict(r=score(modes[r]),counts=len(pred),
                                                   signMatches=int((np.sign(pred)==np.sign(published)).sum()),
                                                   medianError=float(np.median(np.abs(pred-published))),
                                                   minMedianMax=np.quantile(pred,[0,.5,1]).tolist())
                steps.append(row)
    result=dict(schema="BKL046_N11_DEMCELS_COEFFICIENT_TRANSFER_V1",rows=steps,headers=headers,
                normalizationTransportQualified=False,usedPublishedUnitsDirectly=True,refitOnN11=False,
                psfMatchingPerformed=False,nativeExecutions=0)
    with (directory/"riscontro.json").open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")
    for row in steps:
        print(row["field"],row["tile"],row["radius"],row.get("published"),
              {k:(v["signMatches"],v["counts"],round(v["medianError"],2)) for k,v in row.get("branches",{}).items()})


if __name__=="__main__":
    main()
