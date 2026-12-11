"""Measure aperture-radius sensitivity with the real M8-M20 mosaics and a fixed cohort."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

PLAN_PIN="3c3e8e141da4ea50228e57f2b81e37ee648b8ebded0ef90efb8a6ee153500e75"


def exact(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def main(baseline, physical, archive, output):
    root=Path(__file__).parent
    plan=json.loads(exact(root/"protocollo.json",PLAN_PIN))
    path=baseline/"trasferisci.py"
    source=exact(path,plan["historicalDriverSha256"]).decode()
    expected=json.loads(exact(baseline/"riscontro.json",plan["historicalReportSha256"]))
    exact(archive,plan["archiveSha256"])
    radii=plan["radiiNativePixels"]
    minimum=plan["minimumSharedApertureFraction"]
    observations={}
    runtime={}

    def capture(ops, star, cal, ch, packed, common):
        np=ops["np"]
        runtime["np"]=np
        runtime["modes"]=ops["MODES"]
        low,high=plan["annulusNativePixels"]
        radius2=ops["R2"]
        annulus=(radius2>=low**2)&(radius2<high**2)
        assert np.array_equal(annulus,ops["RING"]) and np.array_equal(radius2<=36,ops["AP"])
        rim=annulus&common
        if rim.sum()<minimum*annulus.sum():
            return
        gx,gy=(ops[key] for key in ("GX","GY"))

        def xy(mask):
            return np.column_stack([np.ones(mask.sum()),gx[mask],gy[mask]])

        prepared={}
        for combination,counts in packed.items():
            value=np.divide(counts[1:],counts[:1],out=np.zeros_like(counts[1:]),where=counts[:1]>1e-8)
            parameters,_,rank,_=np.linalg.lstsq(xy(rim),value[:,rim].T,rcond=None)
            if rank!=3:
                raise ValueError("Degenerate background annulus")
            prepared[combination]=(value[0],parameters[:,0])
        for r in radii:
            aperture=radius2<=r*r
            core=aperture&common
            if core.sum()<minimum*aperture.sum():
                continue
            design=xy(core)
            flux={combo:float(np.sum(measured[core]-design@params)*ops["DX"]**2)
                  for combo,(measured,params) in prepared.items()}
            observations[star,cal,ch,r]=int(core.sum()),flux

    hook="            flux = {label: {} for label in LABELS}"
    if source.count(hook)!=1:
        raise ValueError("Historical aggregate layout changed")
    scope=dict(__name__="frozen_transfer",capture=capture)
    exec(compile(source.replace(hook,"            capture(ops, star, cal, ch, packed, common)\n"+hook),
                 str(path),"exec"),scope)
    actual=scope["main"](physical,archive)
    if actual!=expected:
        raise ValueError("The fixed-radius historical reference changed")
    np=runtime["np"]
    modes=runtime["modes"]
    labels=scope["LABELS"]
    ids=[row["star"] for row in expected["rows"]]
    if len(ids)!=len(set(ids)) or len(ids)!=53:
        raise ValueError("Historical source roster changed")
    rows=[]
    for row in expected["rows"]:
        for cal in "AB":
            for ch in "RGB":
                star=row["star"]
                results={}
                for radius in radii:
                    data=observations.get((star,cal,ch,radius))
                    if data is None:
                        results[str(radius)]=dict(status="INSUFFICIENT_SHARED_APERTURE")
                        continue
                    pixels,flux=data
                    status="MEASURED" if min(flux.values())>0 else "NONPOSITIVE_FLUX"
                    if radius==6:
                        prior=row["results"][cal][ch]
                        if prior["state"]!=status:
                            raise ValueError("Fixed-radius admissibility changed")
                        if status=="MEASURED":
                            for (mode,label,half),value in flux.items():
                                if abs(prior["flux"][label][mode][half]-value)>2e-8*max(1,abs(value)):
                                    raise ValueError("Fixed-radius historical flux changed")
                    results[str(radius)]=dict(status=status,coreSamples=pixels,
                        flux={label:{m:[flux[m,label,h] for h in (0,1)] for m in modes} for label in labels})
                rows.append(dict(star=star,calibration=cal,channel=ch,radii=results))
    summary={}
    for ch in "RGB":
        common=[star for star in ids if all((star,cal,ch,r) in observations and
                 min(observations[star,cal,ch,r][1].values())>0 for cal in "AB" for r in radii)]
        if len(common)<5:
            raise ValueError("Insufficient common stars")
        comparisons={}
        for r in radii:
            cells=[]
            for cal in "AB":
                for label in labels:
                    scores=[]
                    for mode in modes:
                        pairs=np.array([[observations[star,cal,ch,r][1][mode,label,half] for half in (0,1)]
                                        for star in common])
                        scores.append(200*abs(pairs[:,0]-pairs[:,1])/pairs.sum(axis=1))
                    direct,debayer=scores
                    base=float(np.quantile(direct,.9))
                    later=float(np.quantile(debayer,.9))
                    diff=later-base
                    omitted=[float(np.quantile(np.delete(debayer,i),.9)-np.quantile(np.delete(direct,i),.9))
                             for i in range(len(common))]
                    cells.append(dict(calibration=cal,geometry=label,directP90=base,debayerP90=later,
                                      debayerMinusDirectPp=diff,leaveOneOutMinimumPp=min(omitted),
                                      leaveOneOutMaximumPp=max(omitted),
                                      leaveOneOutSpansZero=min(omitted)<=0<=max(omitted)))
            comparisons[str(r)]=cells
        summary[ch]=dict(commonStars=len(common),starIds=common,results=comparisons,
                         supportByRadius={str(r):dict(Counter(row["radii"][str(r)]["status"]
                            for row in rows if row["calibration"]=="A" and row["channel"]==ch)) for r in radii})
    report=dict(schema="BKL046_M8M20_REAL_CFA_RADIUS_RESULT_V1",protocolSha256=PLAN_PIN,
                historicalReportReproduced=True,archiveSha256=plan["archiveSha256"],frames=14,registeredStars=53,
                result=summary,raw=rows,nativeExecutions=0,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as file:
        json.dump(report,file,indent=2,sort_keys=True,allow_nan=False)
        file.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))