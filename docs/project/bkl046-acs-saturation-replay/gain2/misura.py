"""Compare four gain-2 F606W images with the independent gain-4 short exposure."""
import ast
import hashlib
import json
from pathlib import Path
import sys

deps, historical, source, plan_path, report = map(Path,sys.argv[1:])
sys.path.insert(0,str(deps))
import astropy
from astropy.io import fits
import numpy as np
assert (np.__version__,astropy.__version__)==("2.3.5","7.2.0")


def verified(path,pin):
    data=path.read_bytes()
    assert hashlib.sha256(data).hexdigest()==pin,path
    return data


plan_raw=plan_path.read_bytes()
plan=json.loads(plan_raw)
script=verified(historical/"verifica.py",plan["historicalCode"])
baseline=json.loads(verified(historical/"riscontro.json",plan["historicalReport"]))
cfg=json.loads(verified(historical/"protocollo.json",baseline["protocolSha256"]))
screen=json.loads(verified(source/"riscontro.json",cfg["referenceReport"]))
wanted={"verify","digest","checked","cut","register","load_stamp","photometry"}
nodes=[n for n in ast.parse(script).body if isinstance(n,ast.FunctionDef) and n.name in wanted]
assert {n.name for n in nodes}==wanted
scope=globals()
exec(compile(ast.Module(body=nodes,type_ignores=[]),"pinned_acs_photometry.py","exec"),scope)
pins={
    "j8mj90pmq":(9661,"WFC1-2K",4,"7b03133945d30bf20770024dbbe850c3ff5502b833bbead4042bd8b82bd4eceb"),
    "j8mj90pnq":(9661,"WFC1-2K",4,"22b972f39fbedda524d65936812762e8f33881da9b0eff00701833187a331c76"),
    "j97e04rlq":(10374,"WFC1-1K",2,"5ef7f0c2a55c1ba7c2cb59c7169d2e5f3211d9458b3a400a30ddf6b811ae9abe"),
    "j97e04rmq":(10374,"WFC1-1K",2,"957c6c2c95caa67ccc273de505ee79259185955300b18deca36cd91b01cf126f"),
    "j8v604xdq":(10054,"WFC1-1K",2,"353210bd8df64d31ad0d925e7a601c57c6b0dc15827092a4ebb7e52bb00f4d3e"),
    "j8v604xeq":(10054,"WFC1-1K",2,"63f3f5495eea0bf28e5f2f422736a91023a17840f2def9671339abee8075d185"),
}
by_id={r["obs"]:r for r in screen["images"] if r["identityMatched"]}
assert set(pins)==set(by_id)
pam=fits.getdata(checked(historical/"wfc1_newpam.fits",cfg["pam"]))


def load(obs):
    program,aperture,gain,pin=pins[obs]
    assert len(by_id[obs]["candidates"])==1
    with fits.open(checked(source/(obs+"_flt.fits"),pin),memmap=False) as stack:
        h=stack[0].header
        assert tuple(h[k] for k in ("ROOTNAME","PROPOSID","APERTURE","CCDGAIN","CCDAMP"))==(obs,program,aperture,gain,"B")
        assert "F606W" in (h["FILTER1"],h["FILTER2"])
        sci,=[r for r in stack if r.name=="SCI" and r.header["CCDCHIP"]==1]
        assert sci.header["BUNIT"]=="ELECTRONS"
        shifts=tuple(-float(sci.header[key]) for key in ("LTV1","LTV2"))
        assert shifts==tuple(map(int,shifts))
        photflam=sci.header.get("PHOTFLAM",h.get("PHOTFLAM"))
        assert np.isfinite(photflam) and photflam>0
        return dict(sci=sci.data,dq=stack["DQ",sci.ver].data,err=stack["ERR",sci.ver].data,
                    peak=tuple(by_id[obs]["candidates"][0]["peakXYZeroBased"]),ltv=tuple(map(int,shifts)),
                    exptime=h["EXPTIME"],expstart=h["EXPSTART"],photflam=photflam)


short=load("j8mj90pmq")
n=max(v[1] for v in cfg["skyAnnuli"])
y,x=np.mgrid[-n:n+1,-n:n+1]
dist=np.hypot(x,y)
ss,se,sd=load_stamp(short,short["peak"],n,pam)
assert not np.any(sd&(256|2048))
results=[]
for obs,(program,aperture,gain,pin) in list(pins.items())[1:]:
    long=load(obs)
    try:
        center,alignment=register(short,long,cfg)
    except ValueError as exc:
        results.append(dict(exposure=obs,state="ALIGNMENT_REFUSED",reason=str(exc)))
        continue
    ls,le,ld=load_stamp(long,center,n,pam)
    fullwell=(ld&256)!=0
    assert np.any(fullwell) and not np.any(ld&2048)
    assert not fullwell[dist>cfg["bleedSearchPx"]].any()
    hard=np.isin(sd,[0,64])&np.isin(ld,[0,64])
    retained=np.isin(sd,[0,64])&np.isin(ld,[0,64,256,320])
    rows=[]
    for inner,outer in cfg["skyAnnuli"]:
        sky=hard&(dist>=inner)&(dist<=outer)
        for radius in (5,10,20,30):
            circle=dist<=radius
            for name,(sr,lr) in {"sharedExcluded":(hard,hard),"longOnlyExcluded":(retained,hard),
                                 "sharedRetained":(retained,retained)}.items():
                a,ae,_=photometry(ss,se,sky,circle&sr,short["exptime"])
                b,be,_=photometry(ls,le,sky,circle&lr,long["exptime"])
                ratio=b/a
                flux_ratio=ratio*long["photflam"]/short["photflam"]
                rows.append(dict(mode=name,radius=radius,sky=[inner,outer],shortRate=a,longRate=b,
                                 ratePercent=100*(ratio-1),fluxPercent=100*(flux_ratio-1),
                                 fluxErrOnlyPercent=100*flux_ratio*float(np.hypot(ae/a,be/b)),
                                 shortPixels=int((circle&sr).sum()),
                                 longPixels=int((circle&lr).sum())))
    primary=[r for r in rows if r["radius"]==20 and r["mode"]=="sharedRetained"]
    if program==9661:
        expected=[r["longMinusShortPercent"] for r in baseline["settings"]
                  if r["radiusPx"]==20 and r["mode"]=="circleIncludesRecordedDQ256"]
        np.testing.assert_allclose([r["ratePercent"] for r in primary],expected,atol=1e-12,rtol=0)
    results.append(dict(exposure=obs,program=program,gain=gain,aperture=aperture,state="COMPARED",
                        alignment=alignment,epochSeparationDays=long["expstart"]-short["expstart"],
                        photflam=long["photflam"],fullwell=int(fullwell.sum()),
                        primaryWithin2Percent=all(abs(r["fluxPercent"])<=2 for r in primary),settings=rows))

out=dict(schema=plan["schema"],protocolSha256=hashlib.sha256(plan_raw).hexdigest(),
         shortPhotflam=short["photflam"],reference="j8mj90pmq",results=results,
         scientificClosures=0,nativeExecutions=0)
with report.open("x",encoding="utf-8",newline="\n") as f:
    json.dump(out,f,sort_keys=True,allow_nan=False,indent=2)
    f.write("\n")
