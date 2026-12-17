from collections import Counter
from contextlib import ExitStack
from hashlib import file_digest
import json
from pathlib import Path
import runpy
import sys
import warnings

CODE="b6d860893b40798b3c7df6f3f221aaab77a42a112c4902e94f5bc538eb94bcda"
RESULT="a27d6cd514df7d2719c82c51b538bb957d839467a1deaffa1340fca6d9fc5ccf"
INPUTS="6075638070aa9459e4ad8d7e12c59a6c071d78cd49c693638631b28cca774602"
PAM={1:"025d0f14433531e68eb855f478d3728b6ed4a345dbfd2afb71277140baa31f9c",
     2:"e372a9f1e4409531422b3679b58073967584244de46fcfc27b1a190bf6b005a3"}
RADII=(.10,.25)


def checked(path,expected):
    with path.open("rb") as stream:
        if file_digest(stream,"sha256").hexdigest()!=expected:
            raise ValueError(f"Pin differs: {path.name}")
    return path


def rate(frame,offset,radius,divisions,np):
    points=frame["points"]
    dx=np.gradient(points,axis=1)
    dy=np.gradient(points,axis=0)
    distance=np.linalg.norm(points-offset,axis=-1)
    reach=(np.linalg.norm(dx,axis=-1)+np.linalg.norm(dy,axis=-1))*.5
    use=distance<=radius+reach+1e-12
    grid=(np.arange(divisions)+.5)/divisions-.5
    gy,gx=np.meshgrid(grid,grid,indexing="ij")
    samples=(points[use,None,:]-offset+dx[use,None,:]*gx.reshape(1,-1,1)
             +dy[use,None,:]*gy.reshape(1,-1,1))
    fraction=(np.sum(samples**2,axis=-1)<=radius**2).mean(axis=-1)
    contributes=fraction>0
    if not frame["valid"][use][contributes].all():
        return None
    data=frame["net"][use][contributes].astype(np.float64)
    area=frame["pam"][use][contributes]
    return float(np.sum(data*area*fraction[contributes])/frame["exposure"])


def coordinate_delta(origin,dest,np):
    ext,north=origin.spherical_offsets_to(dest)
    return np.array([ext.arcsec,north.arcsec],dtype=np.float64)


def summarise(rows,np):
    def describe(values):
        if not values:
            return None
        return [float(v) for v in np.quantile(values,[0,.5,.9,1])]
    result=dict(count=len(rows),
                nominalOffsetArcsec=describe([r["nominalErrorArcsec"] for r in rows]),
                leaveOneOutOffsetArcsec=describe([r["leaveOneOutErrorArcsec"] for r in rows]),
                leaveOneOutReduced=sum(r["leaveOneOutErrorArcsec"]<r["nominalErrorArcsec"] for r in rows),
                reportedQuantiles=[0,.5,.9,1],aperture={})
    for i,radius in enumerate(RADII):
        subset=[r["aperture"][i] for r in rows]
        same=[r for r in subset if r["nominalChangePercent"] is not None and r["registeredChangePercent"] is not None]
        result["aperture"][str(radius)]=dict(
            completeThreeCenters=len(same),
            omissions=dict(Counter(r["support"] for r in subset if r["support"]!="COMPLETE")),
            observedNominalAbsPercent=describe([abs(r["nominalChangePercent"]) for r in same]),
            observedRegisteredAbsPercent=describe([abs(r["registeredChangePercent"]) for r in same]),
            maxQuadratureDifferencePp=max((r["quadratureDifferencePp"] for r in same),default=None),
            reducedAbsoluteEffect=sum(abs(r["registeredChangePercent"])<abs(r["nominalChangePercent"]) for r in same))
    return result


def main():
    archive,out,runtime=map(Path,sys.argv[1:])
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy import units as u
    from astropy.coordinates import SkyCoord
    from astropy.io import fits
    from astropy.wcs import WCS,FITSFixedWarning

    shared=archive/"BKL046-Orion-F658N-Drizzle-apertura-indipendente-20261204"
    former=runpy.run_path(str(checked(shared/"verifica.py",CODE)))
    previous=json.loads(checked(shared/"riscontro.json",RESULT).read_bytes())
    inputs=json.loads(checked(shared/"ingressi.json",INPUTS).read_bytes())
    if previous["manifestSha256"]!=INPUTS or previous["roots"]!=[r["root"] for r in inputs["files"]]:
        raise ValueError("Frozen cohort differs")
    pair_results={}
    with ExitStack() as stack,warnings.catch_warnings():
        warnings.filterwarnings("ignore",category=FITSFixedWarning)
        pams={c:stack.enter_context(fits.open(checked(
            archive/"BKL046-ACS-PAM-N11B-47Tuc-20261204"/f"wfc{c}_newpam.fits",pin),memmap=True))[0]
              for c,pin in PAM.items()}
        hds={}
        wcss={}
        for spec in inputs["files"]:
            root=spec["root"]
            path=checked(shared/spec["file"],spec["sha256"])
            hd=stack.enter_context(fits.open(path,memmap=True,do_not_scale_image_data=True))
            hds[root]=hd
            wcss[root]={i:WCS(hd["SCI",i].header,hd).celestial for i in (1,2)}
        primary=previous["roots"][0]
        for pair_index,(label,expected_count) in enumerate((("short",17),("long",5))):
            a,b=previous["roots"][pair_index*2:pair_index*2+2]
            sources=[]
            for row in previous["rows"]:
                if row[label+"Status"]!="ELIGIBLE":
                    continue
                iv,ix,iy=row["anchorExtension"],row["x"],row["y"]
                primary_wcs=wcss[primary][iv]
                original_point=primary_wcs.pixel_to_world(ix,iy)
                primary_frame=None
                if "detectorRate" in row["exposures"][primary]:
                    primary_hdu=hds[primary]
                    chip=primary_hdu["SCI",iv].header["CCDCHIP"]
                    primary_frame=former["stamp"](primary_hdu,iv,primary_wcs,ix,iy,pams[chip],np)
                stored=primary_frame["center"] if primary_frame is not None else original_point
                np.testing.assert_allclose([stored.ra.deg,stored.dec.deg],row["skyIcrs"],rtol=0,atol=1e-10)
                frames=[]
                for root in (a,b):
                    if root==primary:
                        version,x,y=row["anchorExtension"],row["x"],row["y"]
                    else:
                        version,x,y=former["locate"](wcss[root],stored)
                    hd=hds[root]
                    chip=hd["SCI",version].header["CCDCHIP"]
                    frame=former["stamp"](hd,version,wcss[root][version],x,y,pams[chip],np)
                    old=row["exposures"][root]
                    reference=original_point if root==primary else stored
                    np.testing.assert_allclose(frame["center"].separation(reference).arcsec,old["offsetArcsec"],
                                               rtol=0,atol=1e-8)
                    for radius,value in zip(RADII,old["detectorRate"],strict=True):
                        replay=rate(frame,np.zeros(2),radius,48,np)
                        np.testing.assert_allclose(replay,value,rtol=2e-6,atol=2e-8)
                    frames.append(frame)
                sources.append((row,frames))
            if len(sources)!=expected_count:
                raise ValueError("Unexpected frozen eligible count")
            offsets=np.stack([coordinate_delta(v[0]["center"],v[1]["center"],np) for _,v in sources])
            residuals=[]
            for n,(row,(earlier,later)) in enumerate(sources):
                reference=earlier["center"]
                target=later["center"]
                nominal=coordinate_delta(target,reference,np)
                translation=np.median(np.delete(offsets,n,axis=0),axis=0)
                guided=reference.spherical_offsets_by(*(translation*u.arcsec))
                registered=coordinate_delta(target,guided,np)
                aperture=[]
                for radius in RADII:
                    changes=[]
                    for divisions in (48,96):
                        center_rate=rate(later,np.zeros(2),radius,divisions,np)
                        if center_rate is None or center_rate<=0:
                            raise ValueError("Measured reference no longer supported")
                        rates=[rate(later,off,radius,divisions,np) for off in (nominal,registered)]
                        changes.append([100*(v/center_rate-1) if v is not None else None for v in rates])
                    stable=[all(c[i] is not None for c in changes) for i in (0,1)]
                    values=[changes[1][i] if stable[i] else None for i in (0,1)]
                    support={(True,True):"COMPLETE",(False,True):"NOMINAL_DQ",
                             (True,False):"REGISTERED_DQ",(False,False):"BOTH_DQ"}[tuple(stable)]
                    aperture.append(dict(radiusArcsec=radius,support=support,nominalChangePercent=values[0],
                                         registeredChangePercent=values[1],
                                         quadratureDifferencePp=max(abs(changes[0][i]-changes[1][i])
                                                                   for i in (0,1)) if all(stable) else None))
                residuals.append(dict(anchorExtension=row["anchorExtension"],anchorX=row["x"],anchorY=row["y"],
                                      chipEarlier=earlier["chip"],chipLater=later["chip"],frameEarlier=earlier["center"].frame.name,frameLater=later["center"].frame.name,
                                      positionEarlierNativeDeg=[float(reference.ra.deg),float(reference.dec.deg)],
                                      positionLaterNativeDeg=[float(target.ra.deg),float(target.dec.deg)],
                                      positionEarlierIcrsDeg=[float(reference.icrs.ra.deg),float(reference.icrs.dec.deg)],
                                      positionLaterIcrsDeg=[float(target.icrs.ra.deg),float(target.icrs.dec.deg)],
                                      earlierErrorIfNativeCoordinatesTreatedAsIcrsArcsec=float(
                                          reference.separation(SkyCoord(reference.ra,reference.dec,frame="icrs")).arcsec),
                                      measuredEastNorthArcsec=offsets[n].tolist(),
                                      leaveOneOutCorrectionArcsec=translation.tolist(),
                                      nominalErrorArcsec=float(np.linalg.norm(nominal)),
                                      leaveOneOutErrorArcsec=float(np.linalg.norm(registered)),
                                      aperture=aperture))
            pair_results[label]=dict(roots=[a,b],translationEstimateArcsec=np.median(offsets,axis=0).tolist(),
                                     summary=summarise(residuals,np),rows=residuals)
    report=dict(schema="BKL046_ORION_ACS_LEAVE_ONE_OUT_REGISTRATION_V1",
                evidencePins=dict(source=CODE,priorResult=RESULT,ingress=INPUTS),
                reference="external WCS plus measured earlier and later centroids",
                regression="componentwise median using the other sources in the same pair",
                aperture="direct later detector with same background and PAM, moving center only",
                drizzleExecutions=0,nativeExecutions=0,scientificClosures=0,pairs=pair_results)
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(report,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main()

