"""Geometric three-survey feasibility check for the independent M8 field."""

import csv
from hashlib import sha256
from io import BytesIO, StringIO
from itertools import product
import json
from pathlib import Path
import sys


CENTER=(270.9041666667,-24.3866666667)
SIDE=0.32
SIZE=40
MIN_SAMPLES=20
M20_CENTER=(269.8563740082,-24.6630973855)
SHASSA="BKL046-M8-M20-SHASSA-riferimento-v1"
PINS={
    "eso.csv":"3461df53cfc4dbd8b635dca7467fd0f936a27664face6aa04f777d74ae931e7e",
    "irsa.csv":"3cc610826839d91a57ca2b7428df9ee499962120ee7655ed13dde571d06ecea6",
    "119.sm.fits.gz":"eab13658077e233337c4ddb2f973a124503ec460205fc7cb49d2df7dbd01114a",
    "153.sm.fits.gz":"8441f1c58a9b5fef062a6475a2a0b4b420e44df521ca0c3a46e78d75651c019f",
}


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def pinned(path):
    raw=Path(path).read_bytes()
    need(sha256(raw).hexdigest()==PINS[path.name],str(path))
    return raw


def science(root, folder):
    sys.path.insert(0,str(root/"BKL046-ACS-WFC-runtime-7.2.0"))
    import gzip
    import numpy as np
    from astropy import units as u
    from astropy.coordinates import FK5, SkyCoord
    from astropy.io import fits
    from astropy.time import Time
    from astropy.wcs import WCS

    origin=SkyCoord(*CENTER,unit="deg")
    rotation=origin.skyoffset_frame()
    centers=(np.arange(SIZE)-(SIZE-1)/2)*SIDE/SIZE
    delta=(np.arange(5)+0.5)/5-0.5
    x,y=[i.ravel() for i in np.meshgrid(centers,centers)]
    dx,dy=[i.ravel()*SIDE/SIZE for i in np.meshgrid(delta,delta)]
    sky=SkyCoord(lon=(x[:,None]+dx)*u.deg,lat=(y[:,None]+dy)*u.deg,frame=rotation).icrs
    sep=float(origin.separation(SkyCoord(*M20_CENTER,unit="deg")).deg)
    need(sep>float(np.max(origin.separation(sky).deg))+0.22,"Not disjoint from original field")

    def project(ra, dec, frame):
        local=SkyCoord(ra=ra*u.deg,dec=dec*u.deg,frame=frame).transform_to(rotation)
        return local.lon.wrap_at(180*u.deg).deg,local.lat.deg

    def covers(vertices, frame):
        xx,yy=project(vertices[...,0],vertices[...,1],frame)
        xy=np.stack((xx,yy),axis=-1)
        result=np.zeros(sky.shape,dtype=bool)
        targetx=x[:,None]+dx
        targety=y[:,None]+dy
        for vertex in xy:
            edges=np.roll(vertex,-1,axis=0)-vertex
            cross=(edges[:,0,None,None]*(targety-vertex[:,1,None,None])
                   -edges[:,1,None,None]*(targetx-vertex[:,0,None,None]))
            result|=(cross>=0).all(axis=0)|(cross<=0).all(axis=0)
        return result

    eso=list(csv.DictReader(StringIO(pinned(folder/"eso.csv").decode("utf-8-sig"))))
    bands=("NB_659","r_SDSS","i_SDSS")
    need(len(eso)==len({r["dp_id"] for r in eso})==27 and set(r["filter"] for r in eso)==set(bands),"ESO_ROSTER")
    eo={}
    for row in eso:
        region=row["s_region"]
        need(region.startswith("UNION J2000 (") and region.endswith(")"),"ESO_REGION")
        pieces=region[len("UNION J2000 ("):-1].strip().split("POLYGON J2000 ")
        need(not pieces[0] and len(pieces)==33,"ESO_CCD_ROSTER")
        vertices=np.array([list(map(float,piece.split())) for piece in pieces[1:]]).reshape(32,4,2)
        eo[row["dp_id"]]=covers(vertices,FK5(equinox=Time("J2000")))

    irsa=list(csv.DictReader(StringIO(pinned(folder/"irsa.csv").decode("utf-8-sig"))))
    need(len(irsa)==214,"IRSA_ROSTER")
    ztf={}
    for row in irsa:
        name=row["filefracday"]
        need(name not in ztf and row["filtercode"]=="zr" and row["infobits"]=="0"
             and float(row["exptime"])==30 and float(row["seeing"])<=3.3 and float(row["airmass"])<=2.2
             and name[:4] in ("2018","2019"),"IRSA_METADATA")
        vertices=np.array([[[float(row[f"ra{i}"]),float(row[f"dec{i}"])] for i in range(1,5)]])
        ztf[name]=covers(vertices,"icrs")
    ztf_year={}
    for y0 in ("2018","2019"):
        nights={}
        for name, mask in ztf.items():
            if name.startswith(y0):
                day=name[:8]
                if day not in nights:
                    nights[day]=mask.copy()
                else:
                    nights[day]|=mask
        ztf_year[y0]=np.sum(np.stack(list(nights.values())),axis=0),len(nights)

    grids={}
    for field in ("119","153"):
        with fits.open(BytesIO(gzip.decompress(pinned(root/SHASSA/(field+".sm.fits.gz")))),memmap=False) as ff:
            values=ff[0].data
            header=ff[0].header
            need(header["BUNIT"]=="dR","SHASSA_UNIT")
            xx,yy=WCS(header,fix=False).celestial.world_to_pixel(sky[:,12])
            accepted={}
            for cell,(a,b) in enumerate(zip(xx,yy,strict=True)):
                if np.isfinite([a,b]).all():
                    i,j=round(a),round(b)
                    if 0<=i<values.shape[1] and 0<=j<values.shape[0] and np.isfinite(values[j,i]):
                        accepted[cell]=(i,j)
            grids[field]=accepted

    two=(ztf_year["2018"][0]>=1)&(ztf_year["2019"][0]>=1)
    repeated=(ztf_year["2018"][0]>=2)&(ztf_year["2019"][0]>=2)

    def structure(support):
        fine=np.flatnonzero(support.sum(axis=1)>=MIN_SAMPLES)
        return dict(cells=len(fine),samples=int(support[fine].sum()),
                    shassaPixels={field:len({slots[i] for i in fine if i in slots})
                                  for field,slots in grids.items()})

    candidates=[]
    for trio in product(*[[x for x in eso if x["filter"]==band] for band in bands]):
        times=[float(row["t_min"]) for row in trio]
        gap=(max(times)-min(times))*1440
        if gap>115:
            continue
        identifiers=[row["dp_id"] for row in trio]
        union=np.logical_and.reduce([eo[ident] for ident in identifiers])
        common=structure(union&two)
        if common["cells"]:
            candidates.append(dict(identifiers=dict(zip(bands,identifiers,strict=True)),gapMinutes=gap,
                geometry=structure(union),oneNightEachYear=common,twoNightsEachYear=structure(union&repeated)))
    need(candidates,"No VPHAS triple overlaps the annual candidate")
    candidates.sort(key=lambda t:(-max(t["oneNightEachYear"]["shassaPixels"].values()),
                                  -t["oneNightEachYear"]["cells"],t["gapMinutes"],
                                  tuple(t["identifiers"].values())))
    filter_masks={band:np.logical_or.reduce([eo[row["dp_id"]] for row in eso if row["filter"]==band])
                  for band in bands}
    shared=np.logical_and.reduce(list(filter_masks.values()))
    return dict(schema="BKL046_M8_VPHAS_ZTF_SHASSA_GEOMETRY_V1", pins=PINS, centerICRS=list(CENTER),
        separationFromM20ComparisonDeg=sep, sideDeg=SIDE, meshCells=SIZE**2,minFineSamplesPerCell=MIN_SAMPLES,
        samplesPerCell=25,esoCounts={band:sum(row["filter"]==band for row in eso) for band in bands},
        ztfExposures=len(ztf),ztfNights={key:v[1] for key,v in ztf_year.items()},
        ztfObservableChannels=sorted({f'{row["field"]}/{row["ccdid"]}/{row["qid"]}' for row in irsa}),
        allBandUnionOneNightEachYear=structure(shared&two), candidates=candidates,
        releaseCalibrationOrFITSQualityEvaluated=False, scientificClosures=0,nativeExecutions=0)


if __name__=="__main__":
    report=science(Path(sys.argv[1]),Path(sys.argv[2]))
    with Path(sys.argv[3]).open("x", encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")