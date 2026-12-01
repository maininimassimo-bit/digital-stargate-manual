"""Propagate diagonal pixel uncertainty through the two frozen F606W PSF grids."""
from collections import Counter
import gc
from hashlib import file_digest, sha256
from io import BytesIO
from itertools import product
import json
from pathlib import Path
import sys
from zipfile import ZipFile

protocol, archives, short_data, long_data, deps, output = map(Path, sys.argv[1:])
plan_raw = protocol.read_bytes()
plan = json.loads(plan_raw)
sys.path.insert(0,str(deps))
import astropy
from astropy.io import fits
import numpy as np


def pinned_archive(name, fingerprint):
    path = archives/name
    with path.open("rb") as f:
        assert file_digest(f,"sha256").hexdigest()==fingerprint
    return ZipFile(path)


with pinned_archive("BKL046-WFC3-47Tuc-F606W-PSF-ali-v1.zip",plan["tucArchive"]) as z:
    text = z.read("misura.py").decode()
    base_plan = z.read("protocollo.json")
    catalog = json.loads(z.read("riscontro-1.json"))
    assert catalog==json.loads(z.read("riscontro-2.json"))
assert sha256(base_plan).hexdigest()==catalog["protocolSha256"]
with pinned_archive("BKL046-WFC3-LMC-F606W-PSF-v1.zip",plan["lmcArchive"]) as z:
    summary = json.loads(z.read("sintesi.json"))
    lmc = []
    for filename,pin in summary["replayReportSha256"].items():
        raw = z.read("rilettura-1/"+filename)
        assert raw==z.read("rilettura-2/"+filename)
        assert sha256(raw).hexdigest()==pin
        lmc.append(json.loads(raw))
assert (np.__version__,astropy.__version__)==("2.3.5","7.2.0")

# Execute the pinned historical setup through model-bank construction.
start=text.index("raw_protocol=")
end=text.index("with ZipFile(BytesIO(verified(prior",start)
prefix=text[:start]+'''raw_protocol=BASE
p=json.loads(raw_protocol)
s=obj(source/"protocollo.json",p["screeningProtocolSha256"])
'''+text[end:text.index("records=[]",end)]
header='protocol, source, prior, deps, output = map(Path,sys.argv[1:])'
assert prefix.count(header)==1
prefix=prefix.replace(header,"source, prior, deps = SOURCE, METHOD, DEPS")
scope=dict(BASE=base_plan,SOURCE=short_data,
           METHOD=archives/"BKL046-WFC3-P330E-F606W-trasferimento-v1.zip",DEPS=deps)
exec(compile(prefix,"verified_model_setup.py","exec"),scope)
s=scope["s"]
models=scope["f"]
analytic=scope["analytic"]
rng=np.random.default_rng(plan["seed"])
labels=("annulus","northWestImage","northEastImage","southWestImage","southEastImage")
endpoints=("pixelL2","absIntegrated")


def distributions(bank, fit, wing, sigma, observed):
    design = bank[:,fit]
    weights = 1/sigma[fit]**2
    cross = (observed[:,fit]*weights) @ design.T
    square = (design*design) @ weights
    assert (square>0).all()
    pick = np.argmax(np.maximum(cross,0)**2/square,axis=1)
    amplitude = cross[np.arange(len(observed)),pick]/square[pick]
    assert (amplitude>0).all()
    obs_wing=observed[:,wing]
    residual = amplitude[:,None]*bank[pick][:,wing]-obs_wing
    integrated = obs_wing.sum(axis=1)
    assert (integrated>0).all()
    return dict(pixelL2=np.linalg.norm(residual,axis=1)/np.linalg.norm(obs_wing,axis=1),
                absIntegrated=np.abs(residual.sum(axis=1))/integrated,pick=pick)


def check_baseline(banks, reference, fit, wing, error, obs):
    for name,bank in banks.items():
        score=distributions(bank,fit,wing,error,obs[None,:])
        assert score["pick"][0]==reference["metrics"][name]["pick"]
        for key in endpoints:
            assert np.isclose(score[key][0],reference["metrics"][name][key],atol=1e-12,rtol=1e-10)


def compare(banks,fit,wing,error,obs,offsets):
    noise = rng.normal(size=(plan["drawsPerSky"],len(obs)))*error
    cases = {}
    jointly=np.ones(len(noise),dtype=bool)
    for label,offset in zip(labels,offsets,strict=True):
        simulated=obs[None,:]-offset+noise
        results={name:distributions(bank,fit,wing,error,simulated) for name,bank in banks.items()}
        a,b=results["focus"],results["circular"]
        pixel=a["pixelL2"]-b["pixelL2"]
        flux=a["absIntegrated"]-b["absIntegrated"]
        tradeoff=(pixel<0)&(flux>0)
        jointly &= tradeoff
        signs=Counter(f"{int(p)}:{int(f)}" for p,f in zip(np.sign(pixel),np.sign(flux),strict=True))
        cases[label]=dict(offsetElectrons=float(offset),deltaPixelL2=np.quantile(pixel,[.025,.5,.975]).tolist(),
                          deltaAbsIntegrated=np.quantile(flux,[.025,.5,.975]).tolist(),
                          signs=dict(signs),distinctModels={k:len(np.unique(v["pick"])) for k,v in results.items()})
    return dict(cases=cases,allSkyTradeoff=int(jointly.sum()))


def evaluate(exposure, path, fingerprint, report):
    raw=scope["verified"](path,fingerprint)
    observations=[]
    with fits.open(BytesIO(raw),memmap=False) as stack:
        header=stack[0].header
        assert (header["ROOTNAME"],header["FILTER"],header["EXPFLAG"],header["SCAN_TYP"])==(exposure,"F606W","NORMAL","N")
        for chip in (1,2):
            selected=[r for r in report["records"] if r["chip"]==chip and r["status"]=="SCORED"]
            if not selected:
                continue
            sci,=[h for h in stack if h.name=="SCI" and h.header["CCDCHIP"]==chip]
            ext=sci.header["EXTVER"]
            ox,oy=(int(abs(sci.header[k])) for k in ("LTV1","LTV2"))
            pam_all=fits.getdata(BytesIO(scope["verified"](short_data/f"UVIS{chip}wfc3_map.fits",s["pam"][str(chip)])))
            for ref in selected:
                cx,cy=ref["center"]
                half=24
                iy,ix=np.meshgrid(np.arange(-half,half+1)+round(cy),np.arange(-half,half+1)+round(cx),indexing="ij")
                pixels=pam_all[iy+oy,ix+ox]
                im=sci.data[iy,ix].astype(float)*pixels
                err=stack["ERR",ext].data[iy,ix].astype(float)*pixels
                good=(stack["DQ",ext].data[iy,ix]==0)&np.isfinite(im)&np.isfinite(err)&(err>0)
                dx,dy=ix-cx,iy-cy
                rad=dx*dx+dy*dy
                lo,hi=s["skyAnnulus"]
                ann=(rad>=lo**2)&(rad<=hi**2)&good
                sky=float(np.median(im[ann]))
                assert sky==ref["sky"]
                offsets=[0]+[float(np.median(im[ann&cond]))-sky for cond in (
                    (dy<0)&(dx<0),(dy<0)&(dx>=0),(dy>=0)&(dx<0),(dy>=0)&(dx>=0))]
                assert max(map(abs,offsets))==ref["annulusSectorMaxOffset"]
                sl=np.s_[half-11:half+12,half-11:half+12]
                radius=rad[sl].ravel()
                assert np.all(good[sl].ravel()[radius<=100])
                fit=radius<=16
                wing=(radius>16)&(radius<=100)
                obs=(im[sl]-sky).ravel()
                error=err[sl].ravel()
                node=models["plane_index"](scope["grid"],np.array([cx+ox,cy+oy]),chip)
                cube=scope["cube"]
                xx,yy=scope["xx"].ravel(),scope["yy"].ravel()
                focus=np.array([models["sample"](cube[plane,node],xx-x,yy-y)
                                for plane,x,y in product(range(0,len(cube),2),scope["offsets"],scope["offsets"])])
                banks=dict(circular=analytic,focus=focus)
                check_baseline(banks,ref,fit,wing,error,obs)
                measurements=compare(banks,fit,wing,error,obs,offsets)
                observations.append(dict(exposure=exposure,chip=chip,peak=ref["peak"],
                                         baselineTradeoff=ref["ratios"]["pixelL2"]<1<ref["ratios"]["absIntegrated"],
                                         **measurements))
    gc.collect()
    return observations


tuc="iaby01kjq"
rows=evaluate(tuc,short_data/"source"/(tuc+"_flc.fits"),catalog["flcSha256"],catalog)
assert len(rows)==16
for ref in lmc:
    if ref["states"].get("SCORED"):
        obs=ref["exposure"]
        rows.extend(evaluate(obs,long_data/"source"/(obs+"_flc.fits"),ref["flcSha256"],ref))
assert len(rows)==22
out=dict(schema=plan["schema"],protocolSha256=sha256(plan_raw).hexdigest(),
         draws=plan["drawsPerSky"],records=rows,nativeExecutions=0,scientificClosures=0)
with output.open("x",encoding="utf-8",newline="\n") as f:
    json.dump(out,f,sort_keys=True,allow_nan=False,indent=2)
    f.write("\n")
