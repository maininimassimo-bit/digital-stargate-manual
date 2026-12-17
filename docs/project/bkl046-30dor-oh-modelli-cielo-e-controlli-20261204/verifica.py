"""Check which A/C exposures offer an independent sky model and common spatial controls."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import sys
import warnings

root,work,runtime,output=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
import numpy as np
from astropy.io import fits
from astropy.wcs import FITSFixedWarning,WCS

warnings.filterwarnings("ignore",category=FITSFixedWarning)

def verify(path,expected):
    content=path.read_bytes()
    if sha256(content).hexdigest()!=expected:
        raise ValueError(f"Different content: {path.name}")
    return content

manifest_pin="a278e2750015e6b2f01b2096243cfb8e6e4a84bbb79adec66662b3122b776335"
acq=json.loads(verify(work/"acquisizione.json",manifest_pin))
known_logs={"A785":"e683f5be68ed109024bc328d3a2c9d76cb5c51dae0c5dc415a666d280e193c91",
            "A818":"ed3c76d28bb398a97f1376070529a12de4724b7903b9a8fdba27d5cd6676c7e4",
            "A826":"c2caec4efa2dd221b70891f1b3b0bd3e234b4c96b74d2f5f64e62d29a75a1b39",
            "C450":acq["ancillary"]["log"]["sha256"]}
log_root=root/"BKL046-30Dor-A826-origine-e-archivio-20261204"
provenance={}
for label,pin in known_logs.items():
    text=verify((work if label=="C450" else log_root)/f"pipeline-{label}.log",pin).decode()
    methods=sorted(set(re.findall(r"--skymethod=([-\w]+)",text)))
    inputs=sorted(set(re.findall(r"SOF_CONTENT\s+\S*/(r\.MUSE\.\S+?_sky_000[12]\.fits)\s+SKY_(?:LINES|CONTINUUM)\s+CALIB",text)))
    science_ids=sorted(set(re.findall(r"^\[(MUSE\.[^]]+)_pst.rblog\].*Correcting data for barycentric",text,re.M)))
    if len(science_ids)!=4:
        raise ValueError(f"Unexpected science lineage: {label}")
    provenance[label]=dict(logSha256=pin,methods=methods,externalSkyProducts=inputs,
                           scienceRawIds=science_ids,inField20Percent="--skymodel_fraction=0.2" in text)
a=provenance["A826"]["externalSkyProducts"]
if len(a)!=2 or any(provenance[l]["externalSkyProducts"]!=a or provenance[l]["methods"]!=["subtract-model"]
                    for l in ("A785","A818","A826")):
    raise ValueError("A field shared-sky relation changed")
if provenance["C450"]["externalSkyProducts"] or provenance["C450"]["methods"]!=["model"] or not provenance["C450"]["inField20Percent"]:
    raise ValueError("C field sky relation changed")
all_raw=[i for record in provenance.values() for i in record["scienceRawIds"]]
if len(set(all_raw))!=len(all_raw):
    raise ValueError("Science inputs are not disjoint")
reference=root/"BKL046-30Dor-MUSE-cubo-ESO-20261203"/"ADP.2016-07-14T14-17-17.826.fits"
h_ref=fits.getheader(reference,"DATA")
prior_reference = root/"BKL046-30Dor-A826-proiezione-IFU24-20261204"/"riscontro.json"
prior_sha = "0fee8aa9f97cdaf53d13e28d86b5679d877fa2c7659fc271166e3d1a5077cfa8"
reference_sha = sha256(h_ref.tostring().encode("ascii")).hexdigest()
if reference_sha != json.loads(verify(prior_reference,prior_sha))["referenceDataHeaderSha256"]:
    raise ValueError("Frozen DATA WCS changed")
wref=WCS(h_ref).celestial
ny,nx=h_ref["NAXIS2"],h_ref["NAXIS1"]
yg,xg=np.indices((ny,nx))
sky=wref.pixel_to_world(xg,yg)
target=(xg>=222)&(xg<=226)&(yg>=286)&(yg<=290)
distance=np.hypot(xg-224,yg-288)*.2
wave_offsets=np.arange(-10,11)
bright_sides=(abs(wave_offsets)>=6)&(abs(wave_offsets)<=9)

prev=root/"BKL046-30Dor-A826-OH-campo-appaiato-20261204"/"verifica.py"
prior_pin="86f0929f57105dd9e5131e246ca6e66cd18141bdf6b808bbe5a71969097cf307"
src=verify(prev,prior_pin).decode()
piece=src.split("\ndef resample(",1)[1].split("\ncubes=",1)[0].replace("np.zeros((5,*px.shape))","np.zeros((len(data),*px.shape))")
ns={"np":np}
exec(compile("def resample("+piece,str(prev),"exec"),ns)

M={}
wave_by_label={}
labels={r["label"] for r in acq["cubes"]}
if labels!=set(provenance) or len(acq["cubes"])!=4:
    raise ValueError("Cube roster differs")
for cube in acq["cubes"]:
    label=cube["label"]
    with fits.open(BytesIO(verify(work/cube["name"],cube["sha256"])),memmap=False) as file:
        h=file["DATA"].header
        raw_parents={v.removesuffix(".fits") for k,v in file[0].header.items() if re.fullmatch(r"PROV[1-4]",k)}
        if raw_parents!=set(provenance[label]["scienceRawIds"]) or file[0].header["ARCFILE"]!=cube["archiveId"]+".fits":
            raise ValueError("Wrong ESO lineage")
        if h["CTYPE3"]!="AWAV" or h["CD3_3"]!=1.25 or h["BUNIT"]!="10**(-20)*erg/s/cm**2/Angstrom":
            raise ValueError("Incompatible spectral axis or units")
        wave=h["CRVAL3"]+(np.arange(h["NAXIS3"])+1-h["CRPIX3"])*h["CD3_3"]
        center=np.argmin(abs(wave-6568.74))
        index=center+wave_offsets
        if index.min()<0 or index.max()>=len(wave) or np.max(abs(wave[index]-(6568.74+1.25*wave_offsets)))>.015:
            raise ValueError("Fixed spectral selection differs")
        wave_by_label[label]=wave[index].tolist()
        xx,yy=WCS(h).celestial.world_to_pixel(sky)
        M[label]={mode:ns["resample"](xx,yy,file["DATA"].data[index],file["STAT"].data[index],mode)
                  for mode in ("bilinear","nearest")}

def distribution(v):
    if not len(v):
        return dict(n=0)
    return dict(n=len(v),median=float(np.median(v)),q10=float(np.quantile(v,.1)),q90=float(np.quantile(v,.9)),
                negative=int((v<0).sum()))

def line(data,where,hw):
    idx=where+10
    return data[idx]-.5*(data[idx-hw]+data[idx+hw])

side=12
def tile_slices(offset,chosen):
    for y in range(offset,ny-side+1,side):
        for x in range(offset,nx-side+1,side):
            window=np.s_[y:y+side,x:x+side]
            inside=chosen[window]
            if inside.sum()>=12:
                yield window,inside,((y-offset)//side+(x-offset)//side)%2

def analyze(first,second,mode):
    f,f_valid=M[first][mode]
    s,s_valid=M[second][mode]
    shared=f_valid&s_valid
    ctrl=shared&(distance>=5)
    regions={}
    for lo,hi in ((0,3),(3,5),(5,10),(10,60)):
        regions[f"{lo}-{hi}"]=int(np.count_nonzero(shared&(distance>=lo)&(distance<hi)))
    cf=np.mean(f[bright_sides],axis=0)
    cs=np.mean(s[bright_sides],axis=0)
    brightness=(cf+cs)/2
    grad=np.maximum(abs(np.roll(brightness,1,axis=0)-np.roll(brightness,-1,axis=0)),
                    abs(np.roll(brightness,1,axis=1)-np.roll(brightness,-1,axis=1)))
    ctrl&=np.isfinite(grad)
    reports=[]
    for q in (.5,.75):
        if ctrl.sum()<300:
            continue
        limits=[float(np.quantile(arr[ctrl],q)) for arr in (brightness,grad)]
        picked=ctrl&(brightness<=limits[0])&(grad<=limits[1])
        for offset in (0,6):
            tile_rows=list(tile_slices(offset,picked))
            ratios={0:[],1:[]}
            for w,m,group in tile_rows:
                fa,sa=np.median(cf[w][m]),np.median(cs[w][m])
                if fa>0 and sa>0:
                    ratios[group].append(float(sa/fa))
            evaluated=[]
            for held in (0,1):
                scale=float(np.median(ratios[1-held])) if len(ratios[1-held])>=4 else None
                if scale is not None and not 0.05<=scale<=20.0:
                    scale=None
                validation=[(w,m) for w,m,g in tile_rows if g==held]
                metrics={}
                for kind,k in (("unit",1.),("crossFitted",scale)):
                    if k is None:
                        continue
                    v=s-k*f
                    for chan in (0,-4,4):
                        for hw in (1,2):
                            contrast=line(v,chan,hw)
                            values=np.asarray([np.median(contrast[w][m]) for w,m in validation])
                            metrics[f"{kind}_{chan}_{hw}"]=distribution(values)
                evaluated.append(dict(heldTileParity=held,trainedScale=scale,trainingTileCount=len(ratios[1-held]),
                                      metrics=metrics))
            reports.append(dict(quantile=q,tileOffset=offset,selectionPixels=int(picked.sum()),split=evaluated))
    cross=shared&target
    return dict(first=first,second=second,mode=mode,targetSpaxels=int(cross.sum()),overlapByRadius=regions,
                targetContrasts={str(hw):distribution(line(s-f,0,hw)[cross]) for hw in (1,2)},controlSplits=reports)

pairs=[("A818","A785"),("A785","A826"),("A818","A826"),("A826","C450")]
results=[analyze(first,second,mode) for first,second in pairs for mode in ("bilinear","nearest")]
report=dict(schema="BKL046_30DOR_CROSS_SKY_REDUCTION_CONTROL_V1",
            acquisitionSha256=manifest_pin,commonWcsUtilitySha256=prior_pin,
            sharedSkyProductsA=a,referenceDataHeaderSha256=reference_sha,provenance=provenance,waveByLabel=wave_by_label,
            absoluteSkyModelVerified=False,results=results,scientificClosures=0,nativeExecutions=0)
with output.open("x", encoding="utf-8",newline="\n") as f:
    print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False),file=f)
