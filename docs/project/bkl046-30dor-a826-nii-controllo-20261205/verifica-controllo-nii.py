"""Predict a co-moving H-alpha centre from [N II] in matched ESO apertures."""
from hashlib import file_digest
import json
import re
from pathlib import Path
import sys

project,work,runtime,scipy,output=map(Path,sys.argv[1:])
sys.path[:0]=[str(scipy),str(runtime)]
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from scipy.optimize import least_squares

REST={"NII6548":6548.05,"NII6583":6583.45}
HA=6562.80
C=299792.458
OH=6568.780
WINDOWS={"NII6548":(6547.0,6560.25),"NII6583":(6582.0,6597.5)}
PIVOT=265.0


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def fit(wavelength,flux,lines):
    x,y,start,lower,upper=[],[],[PIVOT,70.],[120.,20.],[420.,150.]
    scales=[]
    for name in lines:
        low,high=WINDOWS[name]
        picked=(wavelength>=low)&(wavelength<=high)&np.isfinite(flux)
        xx,yy=wavelength[picked],flux[picked]
        if len(xx)<9:
            raise ValueError(f"{name}: insufficient finite wavelength samples")
        scale=max(float(np.ptp(yy)),1e-100)
        yy=yy/scale
        middle=float(np.median(yy))
        x.append(xx)
        y.append(yy)
        scales.append(scale)
        start.extend([max(float(yy.max())-middle,.02),middle,0.])
        lower.extend([0.,-np.inf,-np.inf])
        upper.extend([np.inf,np.inf,np.inf])

    def residual(params):
        velocity,width=params[:2]
        parts=[]
        for i,name in enumerate(lines):
            rest=REST[name]
            centre=rest*(1+velocity/C)
            sigma=rest*width/C
            a,baseline,slope=params[2+i*3:5+i*3]
            xx=x[i]-centre
            parts.extend(baseline+slope*xx+a*np.exp(-.5*(xx/sigma)**2)-y[i])
        return np.array(parts)
    solved=least_squares(residual,start,bounds=(lower,upper),loss="soft_l1",f_scale=.1)
    velocity,width=map(float,solved.x[:2])
    diagnostics={}
    for i,name in enumerate(lines):
        rest=REST[name]
        diagnostics[name]={"centreA":rest*(1+velocity/C),"samples":len(x[i]),
                           "peak":float(solved.x[2+i*3]*scales[i])}
    return {"valid":bool(solved.success and not np.any(solved.active_mask[:2])
                         and all(line["peak"]>0 for line in diagnostics.values())),
            "velocityKmS":velocity,"widthKmS":width,"predictedComovingHaA":HA*(1+velocity/C),
            "normalizedRms":float(np.sqrt(np.mean(solved.fun**2))),"lines":diagnostics}


def sampled(data,var,xx,yy,method):
    if method=="nearest":
        points=[(np.rint(xx).astype(int),np.rint(yy).astype(int),np.ones(xx.shape))]
    else:
        x0,y0=np.floor(xx).astype(int),np.floor(yy).astype(int)
        dx,dy=xx-x0,yy-y0
        points=[(x0,y0,(1-dx)*(1-dy)),(x0+1,y0,dx*(1-dy)),
                (x0,y0+1,(1-dx)*dy),(x0+1,y0+1,dx*dy)]
    valid=np.ones((len(data),*xx.shape),bool)
    result=np.zeros_like(valid,dtype=float)
    for x,y,w in points:
        inside=(0<=x)&(x<data.shape[2])&(0<=y)&(y<data.shape[1])
        x=np.clip(x,0,data.shape[2]-1)
        y=np.clip(y,0,data.shape[1]-1)
        values,variances=data[:,y,x],var[:,y,x]
        usable=inside&np.isfinite(values)&np.isfinite(variances)&(variances>0)
        valid&=usable|(w<1e-10)
        result+=np.where(usable,values,0.)*w
    return result,valid


reference=project/"BKL046-30Dor-A826-finestra-combinazione-20261205/griglia-eso-verificata/output-wcs.fits"
if digest(reference)!="71eb59ca6b5ea8ea5d9edcdfd0464ee5f82684c2355c62d0bc92980ce542d4cb":
    raise ValueError("A826 sky grid differs")
grid=WCS(fits.getheader(reference)).celestial
cy,cx=np.mgrid[238:339,174:275]
sky=grid.pixel_to_world(cx,cy)
distance=np.hypot(cx-224,cy-288)*.2
regions={"target25":(abs(cx-224)<=2)&(abs(cy-288)<=2),
         "annulus1.5-6arcsec":(distance>=1.5)&(distance<6),
         "annulus6-10arcsec":(distance>=6)&(distance<10)}
claims=json.loads((work/"acquisizione.json").read_bytes())
if [row["label"] for row in claims]!=["A785","A818","A826"]:
    raise ValueError("Expected the three A products")
log_pins={"A785":"e683f5be68ed109024bc328d3a2c9d76cb5c51dae0c5dc415a666d280e193c91",
          "A818":"ed3c76d28bb398a97f1376070529a12de4724b7903b9a8fdba27d5cd6676c7e4",
          "A826":"c2caec4efa2dd221b70891f1b3b0bd3e234b4c96b74d2f5f64e62d29a75a1b39"}
corrections={}
for label,expected in log_pins.items():
    leaf=project/f"BKL046-30Dor-A826-origine-e-archivio-20261204/pipeline-{label}.log"
    if digest(leaf)!=expected:
        raise ValueError(f"{label}: archival pipeline log differs")
    values=[float(value) for value in re.findall(
        r"Correcting data for barycentric radial velocity of ([-.\d]+) km/s",
        leaf.read_text(encoding="utf-8"))]
    if len(values)!=4:
        raise ValueError(f"{label}: four barycentric corrections are required")
    corrections[label]=values
# A conservative separation bound includes either sign and the rounding of the archived corrections.
oh_bounds={label:OH*(max(map(abs,values))+.005)/C for label,values in corrections.items()}
fits_data={}
q=[]
for claim in claims:
    path=work/claim["name"]
    if path.stat().st_size!=claim["bytes"] or digest(path)!=claim["sha256"]:
        raise ValueError(f"{path.name}: ESO data differ from acquisition")
    with fits.open(path,memmap=True) as hdus:
        data,var=(hdus[x] for x in ("DATA","STAT"))
        h=data.header
        if (h["CTYPE3"]!="AWAV" or h["CUNIT3"]!="Angstrom" or hdus[0].header["SPECSYS"]!="BARYCENT"
            or data.shape!=var.shape):
            raise ValueError("Unexpected archival spectral frame")
        wave=h["CRVAL3"]+(np.arange(data.shape[0])+1-h["CRPIX3"])*h["CD3_3"]
        xx,yy=WCS(h).celestial.world_to_pixel(sky)
        fits_data[claim["label"]]=(wave,{mode:sampled(data.data,var.data,xx,yy,mode)
                                         for mode in ("nearest","bilinear")})
    q.append(claim["sha256"])

results={}
for mode in ("nearest","bilinear"):
    mask=np.logical_and.reduce([row[1][mode][1].all(axis=0) for row in fits_data.values()])
    areas={}
    for name,region in regions.items():
        current=mask&region
        results_here={}
        for label,(wave,modes) in fits_data.items():
            if not current.any():
                raise ValueError("No common finite samples in requested area")
            val=np.median(modes[mode][0][:,current],axis=1)
            joint=fit(wave,val,tuple(REST))
            singles={line:fit(wave,val,(line,)) for line in REST}
            separation=abs(joint["predictedComovingHaA"]-OH)
            results_here[label]={"joint":joint,"individual":singles,
                                 "absoluteHaToOhSeparationBoundA":[max(0.,separation-oh_bounds[label]),
                                                                   separation+oh_bounds[label]]}
        areas[name]={"commonSpaxels":int(current.sum()),"cubes":results_here}
    results[mode]=areas

# Check the model against independently generated profiles with known centroid.
wave=np.arange(6545.,6600.1,1.25)
velocity,width=274.,61.
fixture=230.+.001*(wave-6570)
for i,(name,rest) in enumerate(REST.items()):
    fixture+=(190.+250*i)*np.exp(-.5*((wave-rest*(1+velocity/C))/(rest*width/C))**2)
check=fit(wave,fixture,tuple(REST))
if not check["valid"] or abs(check["velocityKmS"]-velocity)>0.01:
    raise ValueError("Fit did not recover injected centroid")
report={"scope":"published ESO cubes on registered common pixels in a barycentric air-wavelength frame",
        "sourceSha256":q,"restWavelengthsA":REST|{"Halpha":HA},"topocentricOhReferenceA":OH,
        "observedBarycentricCorrectionsKmS":corrections,"ohBarycentricShiftEnvelopeA":oh_bounds,
        "syntheticControl":check,"results":results,"scientificEquivalenceVerified":False}
with output.open("x",encoding="utf-8",newline="\n") as out:
    json.dump(report,out,sort_keys=True,indent=2)
    out.write("\n")
print(json.dumps({mode:{key:{"spaxels":item["commonSpaxels"],
              "ha":{name:r["joint"]["predictedComovingHaA"] for name,r in item["cubes"].items()}}
              for key,item in groups.items()} for mode,groups in results.items()}))