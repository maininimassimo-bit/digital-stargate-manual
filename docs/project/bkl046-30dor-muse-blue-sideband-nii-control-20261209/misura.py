"""Test the blue continuum band around the plausible shifted [N II] line on 30 Dor."""
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import sys

ROOT=Path(__file__).parent
PLAN="451cfe033ceea946a11877d447bf6b7e900b7541aac9faf22c3e8ffab2cef0ea"


def checked(path,digest):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def main(runtime,scipy,archive,bank,controls,output):
    plan=json.loads(checked(ROOT/"protocollo.json",PLAN))
    driver=bank/"verifica.py"
    source=checked(driver,plan["bankDriverSha256"]).decode()
    expected=checked(bank/"riscontro.json",plan["bankReportSha256"])
    old_controls=json.loads(checked(controls/"riscontro.json",plan["previousControlSha256"]))
    token='        design = np.stack((np.ones(int(used.sum())),wave[used]-6568),axis=1)'
    select='    maps, windows = {}, {}'
    if source.count(token)!=1 or source.count(select)!=1:
        raise ValueError("Frozen spectral boundaries differ")
    source=source.replace(select,'    select_radius(radius)\n'+select)
    hook='        capture(item["label"], shape, ids[valid], wave, pixels.data, variance.data, iy[ids][valid], ix[ids][valid], step)\n'
    captures={}
    active=None
    def select_radius(radius):
        nonlocal active
        active=radius
    def capture(label,shape,places,wave,data,variance,iy,ix,step):
        if label not in ("A818","A785"):
            return
        import numpy as np
        use=(wave>=6549)&(wave<=6581)
        places3=(np.flatnonzero(use)[:,None],iy[None,:],ix[None,:])
        samples=np.asarray(data[places3],float)
        stats=np.asarray(variance[places3],float)
        captures[active,label]=(shape,places,wave[use],samples,stats,step)
    scope=dict(__file__=str(driver),capture=capture,select_radius=select_radius)
    home=ROOT.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="replay-30dor-nii-",dir=home) as tmp:
        target=Path(tmp).resolve(strict=True)
        if target.parent!=home or not target.name.startswith("replay-30dor-nii-"):
            raise ValueError("Unexpected temporary directory")
        args=sys.argv
        try:
            sys.argv=[str(driver),str(runtime),str(scipy),str(archive),str(target/"sample.json")]
            exec(compile(source.replace(token,hook+token),str(driver),"exec"),scope)
        finally:
            sys.argv=args
        if (target/"sample.json").read_bytes()!=expected:
            raise ValueError("Previous line report differs")
    if len(captures)!=4:
        raise ValueError("Expected two apertures and two A visits")
    np=scope["np"]
    ranges=plan["observedAirAngstrom"]
    samples=[]
    for (_,radius),entry in scope["scope"]["qualified"].items():
        for label in ("A818","A785"):
            shape,places,wave,data,stats,step=captures[radius,label]
            masks={k:(wave>=lo)&(wave<=hi) for k,(lo,hi) in ranges.items()}
            fit_support={name:masks[name]|masks["red"] for name in ("originalBlue","trimBlue","lowerBlue")}
            mask_summary={k:wave[m].tolist() for k,m in masks.items()}
            basis=np.stack((np.ones(len(wave)),wave-6568.),axis=1)
            line=masks["line"]
            for name,fit in fit_support.items():
                blue_count=int(masks[name].sum())
                for scenario,(a,b) in entry["sample"].items():
                    row=dict(radius=radius,exposure=label,scenario=scenario,blue=name,windows=mask_summary)
                    if blue_count<2 or masks["red"].sum()<2 or line.sum()<2:
                        samples.append(dict(row,status="INSUFFICIENT_CHANNELS",blueChannels=blue_count))
                        continue
                    used=fit|line
                    valid=(np.isfinite(data[used]).all(axis=0)&np.isfinite(stats[used]).all(axis=0)
                           &(stats[used]>0).all(axis=0))
                    spatial=np.zeros(int(np.prod(shape)),dtype=bool)
                    spatial[places]=valid
                    spatial=spatial.reshape(shape)
                    if not np.all(spatial[a|b]):
                        samples.append(dict(row,status="FROZEN_PIXEL_SUPPORT_LOST",missing=int(np.sum((a|b)&~spatial))))
                        continue
                    coeff=np.linalg.lstsq(basis[fit],data[fit][:,valid],rcond=None)[0]
                    rem=data[:,valid]-basis@coeff
                    def score(select):
                        values=np.full(int(np.prod(shape)),np.nan)
                        values[places[valid]]=rem[select].sum(axis=0)*step
                        grid=values.reshape(shape)
                        return [float(grid[a].mean()-np.median(grid[b])),float(grid[a].mean()-grid[b].mean())]
                    out=score(line)
                    comparison=old_controls["byAperture"][str(radius)]["scenarios"][scenario][label]["affine"]["full"]["signedContrast"]
                    if name=="originalBlue":
                        np.testing.assert_allclose(out,comparison,rtol=0,atol=2e-8)
                    probe=masks["niiProbe"]&~fit
                    context=None
                    if probe.sum()>=2 and np.isfinite(rem[probe]).all() and (stats[probe][:,valid]>0).all():
                        context=score(probe)
                    samples.append(dict(row,status="MEASURED",blueChannels=blue_count,signedHalphaContrast=out,
                                        signedRelativeChangePct=[float(100*(v-p)/p) for v,p in zip(out,comparison)],
                                        niiOffFitContrast=context,niiOffFitChannels=int(probe.sum())))
    result=dict(schema=plan["schema"],planSha256=PLAN,priorLineReportByteReproduced=True,results=samples,
                physicalLineIdentified=False,interInstrumentCalibration=False,nativeExecutions=0,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(result,writer,sort_keys=True,indent=2,allow_nan=False)
        writer.write("\n")


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
