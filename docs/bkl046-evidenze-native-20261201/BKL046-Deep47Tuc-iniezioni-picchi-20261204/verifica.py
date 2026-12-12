"""Measure nonidentical empirical-profile injection response in the four fixed blends."""
from hashlib import sha256
import json
from pathlib import Path
import sys


HERE=Path(__file__).resolve().parent
SOURCE=HERE.parent/"BKL046-Deep47Tuc-profilo-empirico-20261204"
PINS={"verifica.py":"a2a2e8b18e79b23eacbc764180b744b90e1e62c6badee8f2d9f7f0fd96edee72",
      "riscontro.json":"98126cf38015fa7630f85a59a4b597b0241e729bbeab1d08047631dfab5b3b8e"}
MAGNITUDES=(18,19,20,21,22,23,24,25,26)
INJECTION_SHIFT=.455


def get(name):
    raw=(SOURCE/name).read_bytes()
    if sha256(raw).hexdigest()!=PINS[name]:
        raise ValueError(f"Pin differs: {name}")
    return raw


def replace(text,old,new):
    if text.count(old)!=1:
        raise ValueError("Frozen injection anchor changed")
    return text.replace(old,new)


def main():
    report,scratch=map(Path,sys.argv[1:])
    if scratch.drive!="O:" or scratch.exists():
        raise ValueError("Scratch must be a new file on O:")
    code=get("verifica.py").decode()
    code=replace(code,"    def fit(centre,nearby,order):",
                      "    def fit(centre,nearby,order,*,inject=None):")
    code=replace(code,"        samples=strip[yy[keep],xx[keep]]",'''        samples=strip[yy[keep],xx[keep]]
        if inject is not None:
            artificial,shift,flux=inject
            dx=xx[keep]-centre[0]-shift[0]
            dy=yy[keep]-centre[1]-shift[1]
            samples=samples+flux*map_coordinates(artificial,np.array([dy+PSF_RADIUS,dx+PSF_RADIUS]),order=3,
                                                 mode="constant",cval=0,prefilter=True)''')
    code=replace(code,"    targets=[]",'''    zero_points=[float(catalogue[i,3]+2.5*np.log10(profiles[i][1])) for i in training]
    zero_point=float(np.median(zero_points))
    models=[(int(catalogue[i,0]),profiles[i][0]/profiles[i][1]) for i in withheld]
    shifts=((0.,0.),(INJECTION_SHIFT,0.),(-INJECTION_SHIFT,0.),(0.,INJECTION_SHIFT),(0.,-INJECTION_SHIFT))
    targets=[]''')
    code=replace(code,"        targets.append(dict(occurrence=row[\"occurrence\"],neighbors=[int(catalogue[i,0]) for i in close],",'''
        # The design and extraction coordinates are fixed, so direct refits must be affine in flux.
        # Evaluate that identity at two fluxes using different observed pixels from the fit template.
        injection=[]
        for order in (1,2):
            baseline=diagnostics[str(order)]["amplitude"]
            responses=[]
            unit=10**((zero_point-21)/2.5)
            for identity,model in models:
                for shift in shifts:
                    one=fit(centre,xy[close],order,inject=(model,shift,unit))["amplitude"]
                    two=fit(centre,xy[close],order,inject=(model,shift,2*unit))["amplitude"]
                    response=(one-baseline)/unit
                    if not np.isclose(two-baseline,2*(one-baseline),rtol=1e-8,atol=1e-7):
                        raise ValueError("Expected affine response changed")
                    responses.append(dict(heldOutProfileId=identity,offsetPixels=shift,incrementPerInput=response))
            increments=np.array([item["incrementPerInput"] for item in responses])
            magnitudes=[]
            for magnitude in MAGNITUDES:
                flux=10**((zero_point-magnitude)/2.5)
                measured=baseline+increments*flux
                magnitudes.append(dict(inputMagnitude=magnitude,inputMosaicApertureFlux=float(flux),
                     positiveRecovered=int((measured>0).sum()),
                     withinHalfMagnitude=int(np.count_nonzero((measured/flux>=10**(-.5/2.5))&
                                                             (measured/flux<=10**(.5/2.5)))),
                     medianMeasuredOverInjected=float(np.median(measured/flux))))
            injection.append(dict(backgroundOrder=order,baselineAmplitude=baseline,
                   profiles=len(models),trialOffsets=len(shifts),
                   medianIncrementPerInput=float(np.median(increments)),
                   p10IncrementPerInput=float(np.quantile(increments,.1)),
                   p90IncrementPerInput=float(np.quantile(increments,.9)),
                   results=magnitudes, responses=responses))
        targets.append(dict(occurrence=row["occurrence"],neighbors=[int(catalogue[i,0]) for i in close],
                            injection=injection,''')
    code=replace(code,"                 template=template.tolist(), heldOutFits=hold_results,targets=targets,",
                "                 empiricalApertureZeroPoint=zero_point,"
                " fittedZeroPointRange=[min(zero_points),max(zero_points)],"
                " template=template.tolist(),heldOutFits=hold_results,targets=targets,")
    names={"__file__":str(SOURCE/"verifica.py"),"__name__":"mosaic_injections","MAGNITUDES":MAGNITUDES,"INJECTION_SHIFT":INJECTION_SHIFT}
    exec(compile(code,names["__file__"],"exec"),names)
    original=sys.argv
    try:
        sys.argv=[original[0],str(scratch)]
        from contextlib import redirect_stdout
        import io
        with redirect_stdout(io.StringIO()):
            names["main"]()
        result=json.loads(scratch.read_bytes())
    finally:
        sys.argv=original
        scratch.unlink(missing_ok=True)
    frozen=json.loads(get("riscontro.json"))
    base=[{key:value for key,value in row.items() if key!="injection"} for row in result["targets"]]
    if base!=frozen["targets"]:
        raise ValueError("Original unmodified-pixel fits changed")
    reportable=dict(schema="BKL046_DEEP47TUC_LOCAL_EMPIRICAL_INJECTION_V1",pins=PINS,
                    magnitudes=MAGNITUDES,offsetPixels=INJECTION_SHIFT,unmodifiedBaselineExact=True,
                    empiricalApertureZeroPoint=result["empiricalApertureZeroPoint"],
                    apertureZeroPointRange=result["fittedZeroPointRange"],
                    targets=result["targets"],physicalNoiseCalibrationQualified=False,
                    sourceDetectionCompletenessQualified=False,scientificClosures=0,nativeExecutions=0)
    with report.open("x",encoding="utf-8") as file:
        json.dump(reportable,file,sort_keys=True,indent=2,allow_nan=False)
        file.write("\n")
    for row in reportable["targets"]:
        print(row["occurrence"],[(trial["backgroundOrder"],trial["p10IncrementPerInput"],
              trial["p90IncrementPerInput"],[case["positiveRecovered"] for case in trial["results"]])
                                for trial in row["injection"]])


if __name__=="__main__":
    main()
