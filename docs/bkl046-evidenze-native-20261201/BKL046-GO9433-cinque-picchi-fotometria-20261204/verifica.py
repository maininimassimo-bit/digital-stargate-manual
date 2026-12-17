"""Separate primary and secondary flux in independent F606W/F814W mosaics."""
from hashlib import sha256
import io
import json
from pathlib import Path
import math
import re
import sys

HERE=Path(__file__).parent
BASE=HERE.parent
PRIOR=BASE/"BKL046-GO9433-cinque-picchi-Deep47Tuc-20261204"
DEEP=Path("O:/BKL046-ACS11677-DEEP47TUC-v1")
PINS={"ledger":"a784552905a7eb775a83398ed657cdbe27e55d387cda5b807bf1641e04a0f3be",
      "positions":"21a53d39ed32034554b14d1a7cb84b4bf62fbc70b8e2f96013ee646982b81094",
      "mosaics":"ebad9021715860e482443070a04cc5025f800d6821b0aaa1d90139547673a01a",
      "catalogue":"bcedbc057f9fc1a1dd0fb6d7c02a80a48c04ece8be041ef2ef90748f78d7a943",
      "f606wHeader":"098cdd4cb10134690dd3f180012536dde71b02b2f501cf9bd4bc43818563f784",
      "f814wHeader":"00ad513ba45da7bfbc47a0ec02d5c2ae9ece61a91fcdb7f44f681bae64621b8a"}
PSF=14
FIT=16
APERTURE=6
SHIFTS={"F606W":(0,0),"F814W":(-443.4,-7.54)}

def sha(raw):
    return sha256(raw).hexdigest()

def verified(path,key):
    raw=path.read_bytes()
    if sha(raw)!=PINS[key]:
        raise ValueError(f"Different pinned source: {key}")
    return raw

def main():
    report=Path(sys.argv[1])
    sys.path[0:0]=[str(BASE/"BKL046-F656N-NGC6440-pairability-20261204"/"runtime-scipy"),
                   "O:/BKL046-ACS-WFC-runtime-7.2.0"]
    import numpy as np
    from astropy.io.fits import Header
    from scipy.ndimage import map_coordinates,spline_filter
    from scipy.spatial import cKDTree
    ledger=json.loads(verified(PRIOR/"impronte-raster.json","ledger"))
    positions=json.loads(verified(PRIOR/"coordinate.json","positions"))["rows"]
    mosaics=json.loads(verified(PRIOR/"riscontro.json","mosaics"))["records"]
    catalogue=np.loadtxt(io.BytesIO(verified(DEEP/"catalog.txt","catalogue")),comments="#")
    filenames={}
    for path in ledger:
        match=re.fullmatch(r"(\d+)-(f606w|f814w)-(\d+)-(\d+)\.bin",path)
        if not match:
            raise ValueError("Unexpected archived range")
        star,band,y0,y1=match.groups()
        filenames[(int(star),band.upper())]=(path,int(y0),int(y1))
    yy,xx=np.mgrid[-PSF:PSF+1,-PSF:PSF+1]
    core=xx*xx+yy*yy<=APERTURE**2
    sky_ring=(xx*xx+yy*yy>=11**2)&(xx*xx+yy*yy<=PSF**2)
    bands={}
    for band,offset in SHIFTS.items():
        mag=catalogue[:,3 if band=="F606W" else 5]
        hdr_path=(DEEP/"drz-primary-header.fits" if band=="F606W" else
                  BASE/"BKL046-Deep47Tuc-controprova-F814W-20261204"/"f814w-primary-header.fits")
        h=Header.fromstring(verified(hdr_path,band.lower()+"Header").decode("ascii"),sep="")
        width=h["NAXIS1"]
        xy=catalogue[:,1:3]-1+offset
        distances,_=cKDTree(xy[mag<24]).query(xy,k=2)
        isolated=(mag>=18)&(mag<23)&(distances[:,1]>18)
        windows={}
        for row in positions:
            star=row["source"]
            facts=next(r for r in mosaics if r["source"]==star and r["filter"]==band)
            if not facts["registrationQualified"]:
                raise ValueError("Input photometry registration unqualified")
            path,y0,y1=filenames[(star,band)]
            raw=(PRIOR/path).read_bytes()
            if sha(raw)!=ledger[path]["sha256"] or len(raw)!=(y1-y0)*width*4:
                raise ValueError("Archived pixel range changed")
            points=np.asarray(row[band.lower()])
            x0=int(np.rint(points[0,0]))-125
            origin=np.array([x0,y0])
            pixels=np.frombuffer(raw,">f4").reshape(y1-y0,width)[:,x0:x0+251].astype(float)
            coords=xy-origin
            target=points-origin
            safe=np.all((coords>=2*PSF)&(coords<np.array(pixels.shape[::-1])-2*PSF),axis=1)
            guards=np.linalg.norm(coords[:,None]-target[None],axis=2).min(axis=1)>35
            profiles={}
            for i in np.flatnonzero(isolated&safe&guards):
                x,y=coords[i]
                ix,iy=np.rint([x,y]).astype(int)
                patch=pixels[iy-18:iy+19,ix-18:ix+19]
                if patch.shape!=(37,37) or not np.isfinite(patch).all() or np.any(patch==0):
                    continue
                stamp=map_coordinates(patch,np.array([yy+18+y-iy,xx+18+x-ix]),order=3,prefilter=True)
                stamp-=np.median(stamp[sky_ring])
                flux=float(stamp[core].sum())
                if flux>0 and stamp[PSF,PSF]>0:
                    profiles[int(i)]=(stamp/flux,flux)
            windows[star]=dict(origin=origin,data=pixels,coords=coords,target=target,stars=profiles)
        if len(set(i for w in windows.values() for i in w["stars"]))!=sum(len(w["stars"]) for w in windows.values()):
            raise ValueError("Aperture control reused across windows")
        bands[band]=(mag,windows)

    def fitted(window,centre,sources,coefficient,order,exclude_primary=0):
        x,y=np.rint(centre).astype(int)
        yy,xx=np.mgrid[y-FIT:y+FIT+1,x-FIT:x+FIT+1]
        keep=(xx-centre[0])**2+(yy-centre[1])**2<=FIT**2
        if exclude_primary:
            px,py=sources[0]
            keep&=(xx-px)**2+(yy-py)**2>=exclude_primary**2
        pix=window["data"][yy[keep],xx[keep]]
        if not np.isfinite(pix).all() or np.any(pix==0):
            raise ValueError("Invalid pixel footprint in photometric fit")
        u,v=(xx[keep]-x)/FIT,(yy[keep]-y)/FIT
        profile=[map_coordinates(coefficient,np.array([yy[keep]-point[1]+PSF,xx[keep]-point[0]+PSF]),
                                 order=3,prefilter=False,mode="constant",cval=0) for point in sources]
        background=[np.ones(u.shape),u,v]
        if order==2:
            background.extend([u*u,u*v,v*v])
        design=np.column_stack((*profile,*background))
        solution,_,rank,singular=np.linalg.lstsq(design,pix,rcond=None)
        if rank!=design.shape[1]:
            raise ValueError("Rank-deficient profile fit")
        residual=pix-design@solution
        return dict(amplitudes=[float(value) for value in solution[:len(sources)]],
                    residualRms=float(np.linalg.norm(residual)/(len(pix)-rank)**.5),
                    condition=float(singular[0]/singular[-1]))

    def rotations(window,primary,secondary,neighbours,coefficient,order,exclude_primary=0):
        controls=[]
        for angle in (60,120,180,240,300):
            r=math.radians(angle)
            u,v=secondary-primary
            point=primary+np.array([u*math.cos(r)-v*math.sin(r),u*math.sin(r)+v*math.cos(r)])
            if neighbours and min(np.linalg.norm(q-point) for q in neighbours)<4:
                continue
            control=fitted(window,(primary+point)/2.,[primary,point,*neighbours],coefficient,order,
                           exclude_primary=exclude_primary)
            controls.append(dict(rotationDegrees=angle,secondaryAmplitude=control["amplitudes"][1]))
        return controls

    report_rows=[]
    for band,(mag,windows) in bands.items():
        for star,w in windows.items():
            training=[pair[0] for sid,item in windows.items() if sid!=star for pair in item["stars"].values()]
            if len(training)<8 or not w["stars"]:
                raise ValueError(f"Too few disjoint PSF samples at {star} {band}")
            psf=np.median(training,axis=0)
            psf/=psf[core].sum()
            coeff=spline_filter(psf,order=3)
            checks=[]
            for idx,(_,observed) in w["stars"].items():
                centre=w["coords"][idx]
                model=fitted(w,centre,[centre],coeff,1)["amplitudes"][0]
                checks.append((model-observed)/observed)
            p0=w["target"][0]
            p1=w["target"][1:].mean(axis=0)
            dist_primary=np.linalg.norm(w["coords"]-p0,axis=1)
            primary=int(np.argmin(dist_primary))
            if dist_primary[primary]>2:
                raise ValueError("Target primary differs from catalogue")
            p0=w["coords"][primary]
            around=np.flatnonzero((mag<24)&(dist_primary<25)&(np.arange(len(mag))!=primary)
                                  &(np.linalg.norm(w["coords"]-p1,axis=1)>4))
            neighbours=list(w["coords"][around])
            models={}
            for order in (1,2):
                midpoint=(p0+p1)/2.
                fixed=fitted(w,midpoint,[p0,p1,*neighbours],coeff,order)
                solo=fitted(w,midpoint,[p0,*neighbours],coeff,order)
                one,two=fixed["amplitudes"][:2]
                if one<=0:
                    raise ValueError("Fitted primary flux invalid")
                controls=rotations(w,p0,p1,neighbours,coeff,order)
                dm=float(-2.5*math.log10(two/one)) if two>0 else None
                models[str(order)]=dict(primaryFlux=one,secondaryFlux=two,relativeFlux=two/one,
                                        relativeMagnitude=dm,
                                        secondaryMagnitudeConditionalOnPrimaryCatalogue=float(mag[primary]+dm) if dm is not None else None,
                                        twoSourceRms=fixed["residualRms"],primaryOnlyRms=solo["residualRms"],
                                        designCondition=fixed["condition"],rotatedControls=controls)
            core_sensitivity={}
            for radius in (2,4,6):
                core_sensitivity[str(radius)]={}
                for order in (1,2):
                    fixed=fitted(w,(p0+p1)/2.,[p0,p1,*neighbours],coeff,order,exclude_primary=radius)
                    one,two=fixed["amplitudes"][:2]
                    core_sensitivity[str(radius)][str(order)]=dict(primaryFlux=one,secondaryFlux=two,
                        relativeFlux=two/one if one>0 else None,designCondition=fixed["condition"],
                        residualRms=fixed["residualRms"],rotatedControls=rotations(w,p0,p1,neighbours,coeff,order,radius))
            report_rows.append(dict(source=star,filter=band,primaryCatalogueId=int(catalogue[primary,0]),
                                    referencePrimaryMagnitude=float(mag[primary]),psfTrainingOutOfWindow=len(training),
                                    psfHoldoutInWindow=len(checks),holdoutMedianAbsFractionalApertureError=float(np.median(np.abs(checks))),
                                    neighbourIds=[int(catalogue[i,0]) for i in around],models=models,primaryCoreSensitivity=core_sensitivity))
    data=dict(schema="BKL046_GO9433_FIVE_PEAK_FORCED_PHOTOMETRY_V1",pins=PINS,
              apertureRadiusPixels=APERTURE,fitRadiusPixels=FIT,records=report_rows,
              photometricUncertaintyCalibrated=False,classificationComplete=False,
              falseSplitRateQualified=False,nativeExecutions=0,scientificClosures=0)
    encoded=json.dumps(data,sort_keys=True,allow_nan=False,indent=2)+"\n"
    with report.open("x", encoding="utf-8", newline="\n") as out:
        out.write(encoded)
    print(json.dumps([{key:row[key] for key in ("source","filter","psfTrainingOutOfWindow","psfHoldoutInWindow",
                                               "holdoutMedianAbsFractionalApertureError")}
                      | {"secondary":[model["secondaryFlux"] for model in row["models"].values()]}
                      for row in report_rows]))

if __name__=="__main__":
    main()
