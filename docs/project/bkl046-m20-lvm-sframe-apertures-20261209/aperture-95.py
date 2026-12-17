import csv,gzip,json,runpy,sys
from hashlib import file_digest
from pathlib import Path
import numpy as np
from astropy.coordinates import SkyCoord
import astropy.units as u
b=Path(sys.argv[1])
s=b/'BKL046-M20-LVM-Fibre-15922-20261209'
positions=b/'BKL046-M20-VPHAS-Confidenza-Centro-20261209'/'campioni.csv.gz'
response=b/'BKL046-M20-VPHAS-PSF-Tripla-20261209'/'riscontro.csv.gz'
def read(p):
    with gzip.open(p,"rt",newline="") as stream:
        return list(csv.DictReader(stream))
def sha(p):
    with p.open('rb') as f: return file_digest(f,"sha256").hexdigest()
raw=read(positions)
rows=[r for r in read(response) if r["target"]=="3.0"]
assert [(r["group"],r["gridIndex"]) for r in raw]==[(r["group"],r["gridIndex"]) for r in rows]
keep=np.array([r["group"]=="field" for r in raw])
assert keep.sum()==16641,(keep.sum(),set(r["group"] for r in raw))
source=SkyCoord([float(r["raDeg"]) for r in raw],[float(r["decDeg"]) for r in raw],unit="deg")[keep]
values=np.array([[float(r[k]) if r[k] else np.nan for k in ("haValue","rValue","iValue")] for r in rows])[keep]
good=(np.array([[int(r[k]) for k in ("haMin","rMin","iMin")] for r in rows])[keep]>=90).all(axis=1)
assert good.sum()==9203 and np.isfinite(values[good]).all()
dap={}
with (s/'riscontro.csv').open(newline="") as f:
    for r in csv.DictReader(f):
        if r["fluxPM"] and r["errorPM"] and float(r["errorPM"])>0 and float(r["fluxPM"])/float(r["errorPM"])>=10:
            dap.setdefault(int(r["fiber"]),{})[r["line"]]=float(r["fluxPM"])
with np.load(s/'diretto.npz',allow_pickle=False) as data:
    fiber=data["fiber"]; sky=SkyCoord(data["ra"],data["dec"],unit="deg")
    local=runpy.run_path(str(s/"misura.py"))["local"]
    direct=[]
    for f,ivar,mask in zip(data["flux"],data["ivar"],data["mask"],strict=True):
        measured=[local(data["wave"],f,ivar,mask,line,2.5) for line in (6562.85,6583.45,6548.05)]
        direct.append([q["flux"] for q in measured] if all(q is not None and q["snrDiagonal"]>=10 for q in measured) else None)
center=SkyCoord(270.675,-22.971666666666668,unit="deg")
x,y=[v.arcsec for v in center.spherical_offsets_to(sky)]
sep_limit=17.65
support=[]
for j,(key,pos) in enumerate(zip(fiber,sky,strict=True)):
    if abs(x[j])+sep_limit>450 or abs(y[j])+sep_limit>450 or len(dap.get(int(key),{}))!=3 or direct[j] is None: continue
    in_aperture=pos.separation(source).arcsec<=sep_limit
    n=int(in_aperture.sum())
    sampled=in_aperture&good
    if not n or sampled.sum()/n<0.95: continue
    h,r,i=values[sampled].mean(axis=0)
    lines=dap[int(key)]
    support.append([x[j],y[j],h,r,i,sum(lines.values()),sum(direct[j]),direct[j][0],n])
a=np.array(support)
assert len(a)>0
x,y,ha,r,i,dap_line,direct_line,direct_ha,count=a.T
predictors=np.column_stack([r,i,dap_line,direct_line,direct_ha])
def error(columns,train,test):
    mat=predictors[:,columns]
    z=(mat-mat[train].mean(axis=0))/mat[train].std(axis=0)
    features=np.c_[np.ones(len(z)),z]
    coeff=np.linalg.lstsq(features[train],ha[train],rcond=None)[0]
    return float(np.sqrt(np.mean((features[test]@coeff-ha[test])**2)))
results=[]
for sx,sy in ((-1,-1),(-1,1),(1,-1),(1,1)):
    test=(sx*x>=0)&(sy*y>=0)
    train=np.hypot(np.minimum(sx*x,0),np.minimum(sy*y,0))>2*sep_limit
    if min(train.sum(),test.sum())<15:
        results.append({'quadrant':[sx,sy],'train':int(train.sum()),'test':int(test.sum()),'estimable':False})
        continue
    a0=error([0,1],train,test)
    modes={label:error([0,1,col],train,test) for label,col in (("dap_sum",2),("direct_sum",3),("direct_ha",4))}
    results.append({"quadrant":[sx,sy],"train":int(train.sum()),"test":int(test.sum()),"rmse_ri":a0,"rmse":modes,"relativeImprovement":{k:1-v/a0 for k,v in modes.items()}})
print(json.dumps({"apertures":len(support),"gridSamplesP10P50P90":np.quantile(count,[.1,.5,.9]).tolist(),"folds":results,"sha256":{p.name:sha(p) for p in (positions,response,s/'riscontro.csv',s/'diretto.npz')}}))
