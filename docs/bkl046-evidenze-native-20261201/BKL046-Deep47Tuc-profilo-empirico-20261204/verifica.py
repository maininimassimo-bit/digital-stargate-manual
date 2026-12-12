"""Measure empirical Deep47Tuc PSFs and diagnose forced amplitudes in the registered blend."""
from hashlib import sha256
import io
import json
from pathlib import Path
from statistics import median
import sys


HERE=Path(__file__).resolve().parent
BASE=HERE.parent
OLD=BASE/"BKL046-GO9433-Deep47Tuc-blend-HSC-20261204"
REGISTERED=BASE/"BKL046-Deep47Tuc-registrazione-triangoli-20261204"
CATALOGUE=Path("O:/BKL046-ACS11677-DEEP47TUC-v1/catalog.txt")
PINS={"catalogue":"bcedbc057f9fc1a1dd0fb6d7c02a80a48c04ece8be041ef2ef90748f78d7a943",
      "strip":"c504ba1fa5eb97ac380d7ae9d187a7d256019141568211828fda6cac5516f991",
      "candidate":"14d55e8d591f0ba87b5edb665a9d8ef3fb410793322c461b2f207df563d3bedc"}
OFFSET=(2515,3750)
PSF_RADIUS=14
FIT_RADIUS=12


def read(path,key):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=PINS[key]:
        raise ValueError(f"Pin differs: {key}")
    return raw


def main():
    report=Path(sys.argv[1])
    sys.path[0:0]=[str(BASE/"BKL046-F656N-NGC6440-pairability-20261204"/"runtime-scipy"),
                   "O:/BKL046-ACS-WFC-runtime-7.2.0"]
    import numpy as np
    from scipy.ndimage import map_coordinates
    from scipy.spatial import cKDTree

    strip=np.frombuffer(read(OLD/"deep47tuc-f606w-core-strip.bin","strip"),">f4").reshape(850,10510)[:,2515:3365].astype(float)
    catalogue=np.loadtxt(io.BytesIO(read(CATALOGUE,"catalogue")),comments="#")
    xy=catalogue[:,1:3]-1-OFFSET
    document=json.loads(read(REGISTERED/"riscontro-picchi.json","candidate"))
    target=np.asarray([row["mosaicPixelZeroBased"] for row in document["results"]])-OFFSET
    if document["heldOutRegistrationP90Pixels"]>1.5:
        raise ValueError("Invalid held-out mosaic registration")
    bright=catalogue[:,3]<24
    distance,_=cKDTree(xy[bright]).query(xy,k=2)
    isolated=(catalogue[:,3]>=18)&(catalogue[:,3]<22)&(distance[:,1]>18)
    edge=np.all((xy>25)&(xy<825),axis=1)
    target_guard=np.linalg.norm(xy[:,None,:]-target[None,:,:],axis=2).min(axis=1)>35
    selected=np.flatnonzero(isolated&edge&target_guard)
    selected=selected[np.argsort(catalogue[selected,0],kind="stable")]
    yp,xp=np.mgrid[-PSF_RADIUS:PSF_RADIUS+1,-PSF_RADIUS:PSF_RADIUS+1]
    radius2=xp*xp+yp*yp
    central=radius2<=36
    ring=(radius2>=11**2)&(radius2<=14**2)

    def cut(centre):
        x,y=centre
        data=map_coordinates(strip,np.array([yp+y,xp+x]),order=3,prefilter=True)
        return data-np.median(data[ring])

    profiles={}
    for index in selected:
        normalized=cut(xy[index])
        total=float(normalized[central].sum())
        if np.isfinite(normalized).all() and total>0 and normalized[PSF_RADIUS,PSF_RADIUS]>0:
            profiles[int(index)]=(normalized,total)
    selected=np.array(list(profiles))
    if len(selected)<18:
        raise ValueError("Insufficient independent PSF anchors")
    hold=(np.arange(len(selected))%3)==0
    training=selected[~hold]
    withheld=selected[hold]
    template=np.median([profiles[i][0] for i in training],axis=0)
    template/=template[central].sum()

    def eval_template(dx,dy):
        return map_coordinates(template,np.array([dy+PSF_RADIUS,dx+PSF_RADIUS]),order=3,
                               mode="constant",cval=0,prefilter=True)

    def fit(centre,nearby,order):
        x,y=np.rint(centre).astype(int)
        yy,xx=np.mgrid[y-FIT_RADIUS:y+FIT_RADIUS+1,x-FIT_RADIUS:x+FIT_RADIUS+1]
        delta=(xx-centre[0])**2+(yy-centre[1])**2
        keep=delta<=FIT_RADIUS**2
        u,v=(xx[keep]-x)/FIT_RADIUS,(yy[keep]-y)/FIT_RADIUS
        profile=[eval_template(xx[keep]-coord[0],yy[keep]-coord[1]) for coord in (*nearby,centre)]
        background=[np.ones(u.shape),u,v]
        if order==2:
            background.extend([u*u,u*v,v*v])
        design=np.column_stack((*profile,*background))
        samples=strip[yy[keep],xx[keep]]
        solution,_,rank,singular=np.linalg.lstsq(design,samples,rcond=None)
        if rank!=design.shape[1]:
            raise ValueError("Rank-deficient blended-source fit")
        residual=samples-design@solution
        serial=len(nearby)
        covariance=np.linalg.inv(design.T@design)
        factor=float(covariance[serial,serial]**.5)
        return dict(amplitude=float(solution[serial]),scalingPerUnitPixelRms=factor,
                    residualPixelRms=float(np.linalg.norm(residual)/(len(samples)-rank)**.5),
                    condition=float(singular[0]/singular[-1]),sources=len(nearby))

    hold_results=[]
    for index in withheld:
        estimate=fit(xy[index],(),1)["amplitude"]
        known=profiles[index][1]
        hold_results.append(dict(id=int(catalogue[index,0]), referenceApertureFlux=known,
                                 fittedFlux=estimate,fractionalError=(estimate-known)/known))
    targets=[]
    for row,centre in zip(document["results"],target,strict=True):
        d=np.linalg.norm(xy-centre,axis=1)
        close=np.flatnonzero((d<22)&(catalogue[:,3]<24))
        diagnostics={str(order):fit(centre,xy[close],order) for order in (1,2)}
        targets.append(dict(occurrence=row["occurrence"],neighbors=[int(catalogue[i,0]) for i in close],
                            fitted=diagnostics))
    fractions=[abs(row["fractionalError"]) for row in hold_results]
    outcome=dict(schema="BKL046_DEEP47TUC_EMPIRICAL_PROFILE_V1",pins=PINS,
                 trainingAnchors=len(training),heldOutAnchors=len(withheld),
                 heldOutMedianAbsApertureFractionalError=median(fractions),
                 heldOutP90AbsApertureFractionalError=float(np.quantile(fractions,.9)),
                 template=template.tolist(), heldOutFits=hold_results,targets=targets,
                 fullMosaicCovarianceQualified=False,individualBlendCompletenessQualified=False,
                 nativeExecutions=0,scientificClosures=0)
    with report.open("x",encoding="utf-8") as file:
        json.dump(outcome,file,indent=2,sort_keys=True,allow_nan=False)
        file.write("\n")
    print(json.dumps({key:value for key,value in outcome.items() if key not in ("template","heldOutFits","pins")}))


if __name__=="__main__":
    main()
