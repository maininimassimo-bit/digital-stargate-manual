from hashlib import file_digest
import json,runpy,sys
from pathlib import Path
import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits
p=Path(sys.argv[1])
s=p/'BKL046-M20-LVM-Fibre-15922-20261209'
def quant(values):
    return np.quantile(values,[.1,.5,.9]).tolist()
def tables(hdu):
    a=hdu.data
    selected=[]
    for wl in (6562.85,6583.45,6548.05):
        part=a[(a["model"]=="eline")&np.isclose(a["wl"],wl,rtol=0,atol=.01)]
        d={int(str(row["id"]).split(".")[1]):(row["flux"],row["e_flux"]) for row in part}
        assert len(d)==len(part)==1754
        selected.append(d)
    return selected
with fits.open(s/'dap-mirror.fits',memmap=True) as hdus:
    first=tables(hdus["PM_ELINES"])
    second=tables(hdus["PM_KEL"])
measure=runpy.run_path(str(s/"misura.py"))["local"]
rows=[]
with np.load(s/'diretto.npz',allow_pickle=False) as data:
    for k,f,i,m in zip(data["fiber"],data["flux"],data["ivar"],data["mask"],strict=True):
        direct=[measure(data["wave"],f,i,m,x,2.5) for x in (6562.85,6583.45,6548.05)]
        if not all(q is not None and q["snrDiagonal"]>=10 for q in direct): continue
        arms=[np.array([entry[k] for entry in arm]) for arm in (first,second)]
        if not all(np.all((arm[:,1]>0)&(arm[:,0]>=10*arm[:,1])) for arm in arms): continue
        rows.append((direct[1]["flux"]/direct[0]["flux"],*(arm[1,0]/arm[0,0] for arm in arms),
                     *(arm[1,0]/arm[2,0] for arm in arms)))
a=np.array(rows)
with fits.open(p/'BKL046-M20-Spettri-Riga-ESO-20261209'/'drpall-verificato.fits',memmap=True) as hdus:
    drp=hdus["DRPALL_DR20"].data
    targets=SkyCoord(drp["sci_ra"],drp["sci_dec"],unit="deg")
    separations=SkyCoord(270.675,-22.971666666666668,unit="deg").separation(targets).arcmin
    near=[dict(exposure=int(drp["expnum"][j]),tile=int(drp["tileid"][j]),mjd=int(drp["mjd"][j]),
               separationArcmin=float(separations[j]),target=str(drp["object"][j])) for j in np.argsort(separations)[:5]]
inputs=(s/"dap-mirror.fits", s/"diretto.npz", s/"misura.py",
        p/"BKL046-M20-Spettri-Riga-ESO-20261209"/"drpall-verificato.fits")
pins={}
for path in inputs:
    with path.open("rb") as stream:
        pins[path.name]=file_digest(stream,"sha256").hexdigest()
assert len(a)==613 and len(separations)==169 and np.isfinite(separations).all()
assert near[0]["exposure"]==15922 and near[0]["separationArcmin"]<3 and near[1]["separationArcmin"]>3600
print(json.dumps({"inputSha256":pins,"nativeExecutions":0,"scientificClosures":0,"absoluteFluxQualified":False,"drpCount":len(separations),"drpClosestFive":near,"fibersCommon":len(a),"direct":quant(a[:,0]),
                  "firstPass":quant(a[:,1]),"recommendedPM_KEL":quant(a[:,2]),
                  "absoluteDirectMinusFirstPass":quant(np.abs(a[:,0]-a[:,1])),
                  "absoluteDirectMinusPM_KEL":quant(np.abs(a[:,0]-a[:,2])),
                  "firstPassDoublet":quant(a[:,3]),"recommendedDoublet":quant(a[:,4]),"sameExposure":True}))
