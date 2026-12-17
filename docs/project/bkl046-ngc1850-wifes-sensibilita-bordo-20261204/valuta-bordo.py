"""Bound the sensitivity of a possible WiFeS edge extraction to seeing and sampling."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import math
import sys

HERE=Path(__file__).parent
sys.path[:0]=["O:/BKL046-ACS-WFC-runtime-7.2.0",
             str(HERE.parent/"BKL046-F656N-NGC6440-pairability-20261204/runtime-scipy")]
from astropy.coordinates import SkyCoord,SkyOffsetFrame
import numpy as np
from scipy.special import ndtr

CATALOG=HERE.parent/"BKL046-SPCC-NGC1850-MUSE-cromatico-v693/catalogo-kamann.tsv"
CATALOG_SHA="9b99a6e835dc3a09b3caac0ac508c920045d3976f1318a70ca54d90cdf5c56c4"
ANCHOR="4661271076597871488"
SEEING=(1.2,1.8,2.4)
MARGINS=(-.25,0.,.55,1.25)
PIXELS=((1.,.5),(.5,1.))


def model(fwhm,k,margin,src,fractions):
    dx,dy=k
    sigma=fwhm/(2*math.sqrt(2*math.log(2)))
    x0=-margin
    # The extra extent only prevents outer grid truncation and does not determine the main edge.
    edges=x0+np.arange(0,math.ceil((10.+margin)/dx)+1)*dx
    ys=np.arange(-10.,10.+dy,dy)
    X,Y=np.meshgrid(edges[:-1]+dx/2,ys[:-1]+dy/2)
    xp,yp=src[:,0],src[:,1]
    normal_x=ndtr((edges[1:,None]-xp)/sigma)-ndtr((edges[:-1,None]-xp)/sigma)
    normal_y=ndtr((ys[1:,None]-yp)/sigma)-ndtr((ys[:-1,None]-yp)/sigma)
    psf=(normal_y[:,None,:]*normal_x[None,:,:]).reshape(-1,len(src))
    local=(np.hypot(X,Y)<2.5).ravel()
    column=psf[local,0]
    gain=np.dot(column,column)
    leakage=(column@psf[local,1:])/gain
    weighted=leakage*fractions[1:]
    brightest=np.argsort(weighted)[-3:][::-1]
    # Constant background and the three strongest modeled neighbors in this aperture.
    basis=np.column_stack([column,*[psf[local,1+i] for i in brightest],np.ones(len(column))])
    scale=np.linalg.norm(basis,axis=0)
    normalized=basis/scale
    cond=float(np.linalg.cond(normalized))
    covariance=np.linalg.inv(basis.T@basis)
    single=np.column_stack((column,np.ones(len(column))))
    single_var=np.linalg.inv(single.T@single)[0,0]
    return {"fwhmArcsec":fwhm,"samplingArcsec":[dx,dy],"edgeMarginArcsec":margin,
            "gaussianTargetShareWithinField":float(ndtr(margin/sigma)),
            "unmodeledNeighborContributionToTargetFitFraction":float(weighted.sum()),
            "brightestModeledNeighbors":brightest.tolist(),"fitConditionNumber":cond,
            "targetStdRelativeToSingleSourceAndConstantBackground":float(math.sqrt(covariance[0,0]/single_var))}


def main():
    report=Path(sys.argv[1])
    raw=CATALOG.read_bytes()
    if sha256(raw).hexdigest()!=CATALOG_SHA:
        raise ValueError("CATALOG_PIN")
    table=list(csv.DictReader((line for line in raw.decode().splitlines() if
                               line.strip() and not line.startswith("#")),delimiter="\t"))
    rows=[r for r in table if r.get("Id","").strip().isdigit()]
    matches=[r for r in rows if r["Id"].strip()=="617" and r["GaiaEDR3"].strip()==ANCHOR]
    if len(matches)!=1:
        raise ValueError("CATALOG_ID")
    target=matches[0]
    selected=[target]+[r for r in rows if r["Id"].strip()!="617" and r["F656n"].strip()]
    coord=SkyCoord([float(r["RAJ2000"]) for r in selected],[float(r["DEJ2000"]) for r in selected],
                   unit="deg",frame="fk5").icrs
    offsets=coord.transform_to(SkyOffsetFrame(origin=coord[0]))
    src=np.stack((offsets.lon.wrap_at("180d").arcsec,offsets.lat.arcsec),axis=1)
    src[0]=[0.,0.]
    fractions=10**(-.4*np.array([float(r["F656n"])-float(target["F656n"]) for r in selected]))
    result=[]
    for fwhm in SEEING:
        for margin in MARGINS:
            for sampling in PIXELS:
                row=model(fwhm,sampling,margin,src,fractions)
                row["brightestModeledNeighbors"]=[int(selected[i+1]["Id"]) for i in row["brightestModeledNeighbors"]]
                result.append(row)
    baseline=[r for r in result if r["edgeMarginArcsec"]==.55]
    summary={
        "gaussianTargetFractionRange":[min(r["gaussianTargetShareWithinField"] for r in baseline),
                                      max(r["gaussianTargetShareWithinField"] for r in baseline)],
        "unmodeledNeighborFractionRange":[min(r["unmodeledNeighborContributionToTargetFitFraction"] for r in baseline),
                                         max(r["unmodeledNeighborContributionToTargetFitFraction"] for r in baseline)],
        "relativeTargetStdRange":[min(r["targetStdRelativeToSingleSourceAndConstantBackground"] for r in baseline),
                                  max(r["targetStdRelativeToSingleSourceAndConstantBackground"] for r in baseline)]
    }
    value={"schema":"BKL046_NGC1850_WIFES_F656N_EDGE_SENSITIVITY_V1","catalogSha256":CATALOG_SHA,
           "targetGaiaId":ANCHOR,"localNeighborsWithF656N":len(selected)-1,
           "localCatalogNeighborsMissingF656N":len(rows)-len(selected),
           "scope":"synthetic Gaussian assumptions applied to actual HST catalogue; no observation-level seeing, WCS or F673N modeled",
           "illustrativeMargin55Arcsec":summary,"scenarios":result,"independentSpectrumVerified":False}
    with report.open("x",encoding="utf-8",newline="\n") as file:
        print(json.dumps(value,indent=2,sort_keys=True,allow_nan=False),file=file)
    print(json.dumps(summary,sort_keys=True))


if __name__=="__main__":
    main()
