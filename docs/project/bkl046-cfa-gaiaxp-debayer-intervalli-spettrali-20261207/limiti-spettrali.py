"""Enclose the shared Gaia XP reference sensitivity of the archived color comparisons."""
from hashlib import sha256
import json
from pathlib import Path
import sys

PINS={
    "protocol":"6d406d8641dc2945a04bf6a1bbc3c03b7f4e9e1ac41c7db74db9324376aa228b",
    "rgbDriver":"ca51583d20258e0799e7735e4a891b162b46ed6899e2e267a96cbbaf73fc298f",
    "rgbReference":"541914afb7771171355ae9751f8f62cf123fee74a79acb4f6ed965d34002dc1e",
    "opticalDriver":"ed303b9c005d07928b290d351613d344b37c7cb6f07b37c4a5ef3a29ba5d3e6e",
    "spectra":"bdf8a4418e4f53bfba2c54035d7619585f83875317e179fee55f85812d6a8560",
    "optical":"f74d3f6dbfe4e23a6a0dc6211a91b2e0e2de1733b3a6f4bde764fe571795d372",
    "siril":"a0ffded89e6e3aea6931fc1faa2a792edd561e49919fa9f64e1060449380a11e",
    "prior":"a7f6cf854bd974f6eda3f37efbb3908897f1fdae394b52cab12273452aaeca08",
}
RESPONSES={"pixSonyQE_UVIR_LPro":"pixSony_UVIR_LPro"}
NUMERIC_MARGIN=5e-14
base,packages,dll,optical_file,output=map(Path,sys.argv[1:])


def read(path,key):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=PINS[key]:
        raise ValueError(f"{path.name}: pin differs")
    return raw


def execute(path,text,arguments):
    saved=sys.argv
    env={"__file__":str(path)}
    try:
        sys.argv=[str(path),*map(str,arguments)]
        exec(compile(text,str(path),"exec"),env)
    finally:
        sys.argv=saved
    return env


rgb=base/"BKL046-CFA-GaiaXP-Debayer-Colori-20261207"
driver=rgb/"confronta-gaia.py"
text=read(driver,"rgbDriver").decode("utf-8-sig")
reference=json.loads(read(rgb/"riscontro.json","rgbReference"))
env=execute(driver,text[:text.index("\nevidence = {}")],(base,packages,dll,output))
protocol=json.loads(read(Path(__file__).with_name("protocollo.json"),"protocol"))
folder=base/"BKL046-Bayer-passband-v1"
model_driver=folder/"prove.py"
optical_source,delimiter,_=read(model_driver,"opticalDriver").decode("utf-8-sig").partition('with args.output.open("x"')
assert delimiter
args=["--runtime",str(packages),"--output",str(output)]
for label,path in (("spectra",base/"BKL046-Bayer-XP-GAVO-v1"/"gavo-xp.vot"),
                   ("optical",optical_file),("siril",folder/"imx571-siril.json"),
                   ("prior",base/"BKL046-Bayer-XP-GAVO-v1"/"riscontro.json")):
    read(path,label)
    args+=["--"+label,str(path)]
model=execute(model_driver,optical_source,args)
np=model["np"]
sigmas={str(row["source_id"]):np.asarray(row["flux_error"],dtype=float) for row in model["vt"].to_table()}


def ratio_extreme(f,s,kernel,maximize):
    center=f@kernel.T
    width=s@abs(kernel).T
    if not np.all(center>width):
        raise ValueError("Nonpositive band in spectral box")
    lo=float((center[0]-width[0])/(center[1]+width[1]))
    hi=float((center[0]+width[0])/(center[1]-width[1]))
    for _ in range(64):
        ratio=(lo+hi)/2
        if not lo<ratio<hi:
            break
        direction=kernel[0]-ratio*kernel[1]
        radius=s@abs(direction)
        residual=f@direction+(radius if maximize else -radius)
        if residual>0:
            lo=ratio
        else:
            hi=ratio
    return hi if maximize else lo


def colors_for(field,profile,source_ids):
    grid,response=model["responses"][field][RESPONSES.get(profile,profile)]
    if profile=="pixSonyQE_UVIR_LPro":
        qe=model["sample"]("Sony IMX411/455/461/533/571",grid)
        response=np.asarray(response)*qe
    index=np.searchsorted(model["wave"],grid)
    assert np.array_equal(model["wave"][index],grid)
    values=np.asarray([model["spectra"][key][index] for key in source_ids])
    sigma=np.asarray([sigmas[key][index] for key in source_ids])
    assert np.all(np.isfinite(sigma)) and np.all(sigma>=0)
    dx=np.diff(grid)
    dx=np.r_[dx[0]/2,(dx[:-1]+dx[1:])/2,dx[-1]/2]
    kernel=np.asarray(response)*dx

    def magnitudes(flux):
        band=flux@kernel.T
        assert np.all(band>0)
        return -2.5*np.log10(band[:,0]/band[:,1])

    nominal=magnitudes(values)
    band=values@kernel.T
    jac=2.5/np.log(10)*(kernel[1]/band[:,1,None]-kernel[0]/band[:,0,None])
    q={}
    for scale in protocol["boxMultipliers"]:
        radius=scale*sigma
        low,high=np.asarray([[-2.5*np.log10(ratio_extreme(a,b,kernel,True))-NUMERIC_MARGIN,
                              -2.5*np.log10(ratio_extreme(a,b,kernel,False))+NUMERIC_MARGIN]
                              for a,b in zip(values,radius,strict=True)]).T
        corners=[magnitudes(values+sign*np.sign(jac)*radius) for sign in (-1,1)]
        assert all(np.all((low<=row)&(row<=high)) for row in (nominal,*corners))
        q[str(scale)]=(low,high,corners)
    return nominal,q


def measurements(data,rows,cal):
    return np.asarray([np.mean(data[row["rawId"]][cal]["magnitudesByRouteHalf"],axis=1) for row in rows])


def difference(fitted,observed,truth_fit,truth_test,shared):
    offsets=np.median(fitted-truth_fit[:,None],axis=0)
    residual=observed-truth_test[:,None]-(offsets[0] if shared else offsets)
    first,second=np.quantile(abs(residual),.9,axis=0)
    return float(second-first)


def enclosure(fitted,observed,lo_fit,hi_fit,lo_test,hi_test,shared):
    low=np.median(fitted-hi_fit[:,None],axis=0)
    high=np.median(fitted-lo_fit[:,None],axis=0)
    here=(low[0],high[0]) if shared else (low,high)
    a=observed-hi_test[:,None]-here[1]
    b=observed-lo_test[:,None]-here[0]
    lower=np.where((a<=0)&(b>=0),0,np.minimum(abs(a),abs(b)))
    upper=np.maximum(abs(a),abs(b))
    low_q=np.quantile(lower,.9,axis=0)
    high_q=np.quantile(upper,.9,axis=0)
    return [float(low_q[1]-high_q[0])-NUMERIC_MARGIN,float(high_q[1]-low_q[0])+NUMERIC_MARGIN]


def compare(field,build):
    cohort=env["join"][field]["rows"]
    data=build({row["rawId"] for row in cohort})
    baseline=env["compare"](field,cohort,data)
    if baseline!=reference["fields"][field]:
        raise ValueError("Archived measurement differs")
    fit=[row for row in cohort if row["fit"] and data[row["rawId"]]["A"]["state"]=="MEASURED"]
    test=[row for row in cohort if not row["fit"] and all(item["state"]=="MEASURED" for item in data[row["rawId"]].values())]
    train=measurements(data,fit,"A")
    count=len(fit)
    predictions={row["sourceId"]:row for row in env["prediction"]["fields"][field]["perStar"]}
    result={}
    for profile in env["RESPONSES"][field]:
        keys=[row["sourceId"] for row in fit+test]
        nominal,ranges=colors_for(field,profile,keys)
        np.testing.assert_allclose(nominal,[predictions[key]["colors"][profile] for key in keys],rtol=0,atol=2e-14)
        by_cal={}
        for cal in "AB":
            target=measurements(data,test,cal)
            by_policy={}
            for policy in ("sharedCfaOffset","routeSpecificOffsets"):
                shared=policy=="sharedCfaOffset"
                central=difference(train,target,nominal[:count],nominal[count:],shared)
                expected=np.diff(baseline["models"][profile]["heldout"][cal][policy]["p90AbsoluteResidualMagByRoute"])[0]
                assert abs(central-expected)<=2e-14
                boxes={}
                for scale,(low,high,corners) in ranges.items():
                    bound=enclosure(train,target,low[:count],high[:count],low[count:],high[count:],shared)
                    scores=[difference(train,target,corner[:count],corner[count:],shared) for corner in corners]
                    assert all(bound[0]<=item<=bound[1] for item in (central,*scores))
                    verdict="debayer" if bound[1]<0 else "direct" if bound[0]>0 else "notCertified"
                    boxes[scale]=dict(deltaEnclosure=bound,pairedCoherentCorners=scores,preferenceCertified=verdict)
                by_policy[policy]=dict(centralDelta=central,boxes=boxes)
            by_cal[cal]=by_policy
        result[profile]=by_cal
    return dict(fitUsed=count,heldoutUsed=len(test),models=result)


# Independent analytic controls: a common response cancels; disjoint bins attain the box corners.
f=np.array([3.,5.])
s=np.array([.5,1.])
assert abs(ratio_extreme(f,s,np.array([[2.,2.],[1.,1.]]),True)-2)<1e-14
assert abs(ratio_extreme(f,s,np.identity(2),True)-3.5/4)<1e-14
assert abs(ratio_extreme(f,s,np.identity(2),False)-2.5/6)<1e-14
result=dict(schema="BKL046_GAIA_XP_PAIRED_ROUTE_FLUX_BOX_RESULT_V1",pins=PINS,
    nonlinearFluxBox=True,analyticRatioControlsPassed=True,archivedColorReferenceReplayed=True,
    sharedSpectrumWithinEachScenario=True,refitZeroOnFitOnly=True,confidenceCoverageEstimated=False,
    nativeExecutions=0,scientificClosures=0,
    fields={field:compare(field,build) for field,build in (("M8M20",env["m8_data"]),("IC1805",env["ic_data"]))})
with output.open("x",encoding="utf-8",newline="\n") as writer:
    writer.write(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+"\n")
