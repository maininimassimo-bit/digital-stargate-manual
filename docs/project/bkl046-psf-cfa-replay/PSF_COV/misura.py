"""Run spatially correlated stress variants of the pinned diagonal ERR calculation."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

protocol, archives, short_data, long_data, deps, output = map(Path, sys.argv[1:])
raw=protocol.read_bytes()
plan=json.loads(raw)
bundle=archives/plan["archive"]
assert sha256(bundle.read_bytes()).hexdigest()==plan["archiveSha256"]
output.mkdir()
with ZipFile(bundle) as z:
    text=z.read("misura.py").decode("utf-8-sig")
    previous=z.read("riscontro-1.json")
    assert previous==z.read("riscontro-2.json")
    base=output/"protocollo-diagonale.json"
    base.write_bytes(z.read("protocollo.json"))


def patch(old,new):
    global text
    assert text.count(old)==1,old
    text=text.replace(old,new)


patch('protocol, archives, short_data, long_data, deps, output = map(Path, sys.argv[1:])',
      'protocol, archives, short_data, long_data, deps, output = BASE, ARCHIVES, SHORT, LONG, DEPS, OUT')
position=text.index("def compare(")
text=text[:position]+'''def sky_structure(im, err, ann, quadrants):
    sector=np.zeros(im.shape,dtype=int)
    medians=np.zeros(im.shape,dtype=float)
    for i,cond in enumerate(quadrants):
        valid=ann&cond
        medians[valid]=np.median(im[valid])
        sector[valid]=i+1
    whitened=np.zeros(im.shape,dtype=float)
    whitened[ann]=(im[ann]-medians[ann])/err[ann]
    center=np.median(whitened[ann])
    mad=1.4826*np.median(np.abs(whitened[ann]-center))
    assert mad>0
    mask=ann&(np.abs(whitened-center)<=3*mad)
    result={}
    for axis in ("x","y"):
        image,accepted,labels=(a if axis=="x" else a.T for a in (whitened,mask,sector))
        for lag in (1,2):
            gate=accepted[:,:-lag]&accepted[:,lag:]&(labels[:,:-lag]==labels[:,lag:])
            x,y=image[:,:-lag][gate],image[:,lag:][gate]
            assert len(x)>=100
            rho=float(np.corrcoef(x,y)[0,1])
            assert -1<rho<1
            result[axis+str(lag)]=dict(coefficient=rho,pairs=len(x))
    return dict(pairs=result,whiteRobustScale=float(mad),retainedPixels=int(mask.sum()),annularPixels=int(ann.sum()))


def correlated(noise, rho_x, rho_y):
    side=23
    cube=noise.reshape(-1,side,side).copy()
    for axis,rho in ((2,rho_x),(1,rho_y)):
        work=np.moveaxis(cube,axis,-1)
        factor=np.sqrt(1-rho**2)
        for k in range(1,side):
            work[...,k]=rho*work[...,k-1]+factor*work[...,k]
    return cube.reshape(noise.shape)


'''+text[position:]
patch('''def compare(banks,fit,wing,error,obs,offsets):
    noise = rng.normal(size=(plan["drawsPerSky"],len(obs)))*error''',
      '''def compare(banks,fit,wing,error,obs,offsets,innovation,rho):
    noise = (correlated(innovation,*rho) if rho!=(0.,0.) else innovation)*error''')
patch('''offsets=[0]+[float(np.median(im[ann&cond]))-sky for cond in (
                    (dy<0)&(dx<0),(dy<0)&(dx>=0),(dy>=0)&(dx<0),(dy>=0)&(dx>=0))]''',
      '''quadrants=((dy<0)&(dx<0),(dy<0)&(dx>=0),(dy>=0)&(dx<0),(dy>=0)&(dx>=0))
                offsets=[0]+[float(np.median(im[ann&cond]))-sky for cond in quadrants]
                sky_model=sky_structure(im,err,ann,quadrants)''')
patch('''measurements=compare(banks,fit,wing,error,obs,offsets)
                observations.append(dict(exposure=exposure,chip=chip,peak=ref["peak"],
                                         baselineTradeoff=ref["ratios"]["pixelL2"]<1<ref["ratios"]["absIntegrated"],
                                         **measurements))''',
      '''innovation=rng.normal(size=(plan["drawsPerSky"],len(obs)))
                rho=tuple(sky_model["pairs"][axis+"1"]["coefficient"] for axis in ("x","y"))
                scenarios={name:compare(banks,fit,wing,error,obs,offsets,innovation,corr)
                           for name,corr in (("diagonal",(0.,0.)),("annulusAR1",rho),("highPositiveAR1",(.5,.5)))}
                observations.append(dict(exposure=exposure,chip=chip,peak=ref["peak"],
                                         baselineTradeoff=ref["ratios"]["pixelL2"]<1<ref["ratios"]["absIntegrated"],
                                         skyModel=sky_model,scenarios=scenarios))''')
scope=dict(BASE=base,ARCHIVES=archives,SHORT=short_data,LONG=long_data,DEPS=deps,OUT=output/"riscontro.json")
exec(compile(text,"pinned_spatial_replay.py","exec"),scope)

path=output/"riscontro.json"
record=json.loads(path.read_bytes())
record["diagonalProtocolSha256"]=record["protocolSha256"]
record["protocolSha256"]=sha256(raw).hexdigest()
record["schema"]=plan["schema"]
original=json.loads(previous)
assert len(record["records"])==len(original["records"])==22
for now,before in zip(record["records"],original["records"],strict=True):
    assert all(now[k]==before[k] for k in ("exposure","chip","peak","baselineTradeoff"))
    assert now["scenarios"]["diagonal"] == {k:before[k] for k in ("cases","allSkyTradeoff")}
record["originalDiagonalReportSha256"]=sha256(previous).hexdigest()
record["originalDiagonalReproduced"]=True
with (output/"riscontro-verificato.json").open("x", encoding="utf-8", newline="\n") as f:
    json.dump(record,f,sort_keys=True,allow_nan=False,indent=2)
    f.write("\n")
