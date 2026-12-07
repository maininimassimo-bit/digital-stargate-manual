"""Check stellar astrometric offsets independently of diffuse aperture correlations."""
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys


SOURCE="BKL046-ZTF-M20-Riferimenti-r-Inventario-20261207"
CATALOG="BKL046-ZTF-M20-Censimento-Regione-Ampia-20261207/ps1.csv"
PINS={
    "coverageProgram":"4a7f164a0f614ac9ff94d1f59df9f7e9df3d9b2bd3f764975b86ff1ebe1ae8cd",
    "coverageReport":"4005c2fbcef80362a07be01a6cb4b275c86d4c02c9aeb7a2001887a734cfd1c6",
    "catalog":"f1c3587bc33f4c4614dde2f6bafeae09d9a9f1177eaed95d178c49966af645c8",
}
SITE='        coverage={}'
CALL='        star_check(np,tools,visits,anchor,xs,ys,projections["stack"],image,weight,full_map,wcs(masks[0].header).celestial)\n'


def require(value,reason):
    if not value:
        raise ValueError(reason)


def pinned(path,key):
    raw=path.read_bytes()
    require(sha256(raw).hexdigest()==PINS[key],"SOURCE_PIN:"+key)
    return raw


def centroid(np,image,valid_at,wcs,sky,radius):
    px,py=(float(v) for v in wcs.world_to_pixel(sky))
    if not np.isfinite([px,py]).all():
        return None
    cx,cy=round(px),round(py)
    rim=radius+3
    if not (rim<=cx<image.shape[1]-rim and rim<=cy<image.shape[0]-rim):
        return None
    row,column=np.mgrid[cy-rim:cy+rim+1,cx-rim:cx+rim+1]
    patch=image[row,column]
    valid=np.isfinite(patch)&valid_at(column,row)
    r2=(column-px)**2+(row-py)**2
    inner=r2<=radius**2
    outer=(r2>radius**2)&(r2<=rim**2)
    if (valid&inner).sum()<.85*inner.sum() or (valid&outer).sum()<.65*outer.sum():
        return None
    sky_level=np.median(patch[valid&outer])
    flux=np.maximum(patch[valid&inner]-sky_level,0)
    if flux.sum()<=0:
        return None
    x=float(np.average(column[valid&inner],weights=flux))
    y=float(np.average(row[valid&inner],weights=flux))
    return wcs.pixel_to_world(x,y)


def main(root,work):
    model=root/SOURCE
    script=model/"copertura.py"
    source=pinned(script,"coverageProgram").decode("utf-8-sig")
    previous=json.loads(pinned(model/"riscontro.json","coverageReport"))
    require(source.count(SITE)==1,"ASTROMETRY_SITE")
    catalog=list(csv.DictReader(StringIO(pinned(root/CATALOG,"catalog").decode("utf-8-sig"))))
    candidates=[row for row in catalog if row["rMeanPSFMag"] and 15<=float(row["rMeanPSFMag"])<=17.5
                and int(row["nr"])>=4 and float(row["rMeanPSFMagErr"])<=.03
                and row["rMeanKronMag"] and abs(float(row["rMeanPSFMag"])-float(row["rMeanKronMag"]))<=.12]
    neighbours=[(float(row["raMean"]),float(row["decMean"])) for row in catalog if
                row["rMeanPSFMag"] and 0<float(row["rMeanPSFMag"])<19]
    require(len(catalog)==84058 and len(candidates)>100,"CATALOG_ROSTER")
    report={}

    def star_check(np,tools,visits,anchor,xs,ys,ps_wcs,image,weight,full_map,mask_projection):
        from astropy.coordinates import SkyCoord
        from astropy import units as u
        other=np.asarray(neighbours)
        stars=[]
        rejected=dict(isolation=0,ps1=0,ztf=0)
        positions=namespace["positions"]

        def ps_valid(x,y):
            sky=ps_wcs.pixel_to_world(x,y)
            _,inside,ix,iy=positions(np,mask_projection,sky,full_map.shape)
            return inside&(full_map[iy,ix]==0)&np.isfinite(weight[y,x])&(weight[y,x]>0)

        valid_geometry=0
        strict_all_nights=0
        for row in candidates:
            ra,dec=float(row["raMean"]),float(row["decMean"])
            coord=SkyCoord(ra,dec,unit="deg")
            x,y=(float(value) for value in anchor.world_to_pixel(coord))
            if not (xs.min()<=x<=xs.max() and ys.min()<=y<=ys.max()):
                continue
            valid_geometry+=1
            r2=((other[:,0]-ra)*np.cos(np.deg2rad(dec)))**2+(other[:,1]-dec)**2
            if np.count_nonzero(r2<(12/3600)**2)!=1:
                rejected["isolation"]+=1
                continue
            ps=centroid(np,image,ps_valid,ps_wcs,coord,12)
            if ps is None or float(ps.separation(coord).arcsec)>1.5:
                rejected["ps1"]+=1
                continue
            trajectories=[]
            strict_valid=True
            for night,projection,science,dq in visits:
                strict=centroid(np,science,lambda x,y:dq[y,x]==0,projection,coord,3)
                strict_valid&=strict is not None and float(strict.separation(coord).arcsec)<=2.0
                z=centroid(np,science,lambda x,y:(dq[y,x].astype(np.uint16)&(65535^2050))==0,
                           projection,coord,3)
                if z is None or float(z.separation(coord).arcsec)>2.0:
                    break
                ps_direction=SkyCoord(ps.icrs.ra,ps.icrs.dec,frame="icrs")
                z_direction=SkyCoord(z.icrs.ra,z.icrs.dec,frame="icrs")
                dra,ddec=ps_direction.spherical_offsets_to(z_direction)
                trajectories.append(dict(night=night,east=float(dra.to_value(u.arcsec)),
                    north=float(ddec.to_value(u.arcsec)),separation=float(ps_direction.separation(z_direction).arcsec)))
            if len(trajectories)!=len(visits):
                rejected["ztf"]+=1
                continue
            strict_all_nights+=strict_valid
            stars.append(dict(id=row["objID"],offsets=trajectories))
        require(valid_geometry==len(stars)+sum(rejected.values()),"STAR_ROSTER")
        require(len(stars)>=20,"STAR_SUPPORT:"+str((valid_geometry,len(stars),rejected)))
        statistics={}
        for idx,(night,*_) in enumerate(visits):
            rows=[record["offsets"][idx] for record in stars]
            statistics[night]=dict(medianEast=float(np.median([r["east"] for r in rows])),
                medianNorth=float(np.median([r["north"] for r in rows])),
                medianSeparation=float(np.median([r["separation"] for r in rows])),
                p90Separation=float(np.quantile([r["separation"] for r in rows],.9)),
                maxSeparation=max(r["separation"] for r in rows))
        x0,y0=float(np.median(xs)),float(np.median(ys))
        origin=anchor.pixel_to_world(x0,y0)
        angular=[dict(dx=dx,dy=dy,arcsec=float(origin.separation(anchor.pixel_to_world(x0+dx,y0+dy)).arcsec))
                 for dx,dy in ((0,-32),(0,-64),(0,-96))]
        report.update(stars=stars,candidateGeometry=valid_geometry,rejections=rejected,
                      nightStatistics=statistics,referenceShiftSizes=angular,strictZeroDqAllFour=strict_all_nights,
                      acceptedZtfMaskBits=[1,11])
    namespace={"__name__":"m20_stellar_identity","star_check":star_check}
    exec(compile(source.replace(SITE,CALL+SITE),str(script),"exec"),namespace)
    replay=namespace["main"](root,work)
    require(replay==previous and report,"OPTICAL_COVERAGE_REPLAY")
    return dict(schema="BKL046_M20_PS1_ZTF_STELLAR_OFFSET_CONTROL_V1",pins=PINS,
                catalogueUsedOnlyForCandidatePositions=True,photometricCalibrationQualified=False,
                nativeExecutions=0,scientificClosures=0,result=report)


if __name__=="__main__":
    report=main(Path(sys.argv[1]),Path(sys.argv[2]))
    with Path(sys.argv[3]).open("xb") as stream:
        stream.write((json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode())
    result=report["result"]
    print(len(result["stars"]),json.dumps(result["nightStatistics"]),json.dumps(result["referenceShiftSizes"]))
