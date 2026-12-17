"""Replay saturated-core recomposition under measured Gaia donor shifts."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import runpy
import sys

PIN="1663e532e3fc5f19716273ae49328368e217b5569e1a4371da1b23b4c6c21287"
SOURCE="BKL046-NGC288-Raccordo-Gaia-Guida-Sola-20261207"

def checked(path, expected):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=expected:
        raise ValueError(f"Digest mismatch: {path.name}")
    return raw

def main(base, protocol):
    experiment=json.loads(checked(protocol,PIN))
    code=base/SOURCE/"valuta.py"
    checked(code,experiment["recompositionCodeSha256"])
    previous=json.loads(checked(base/SOURCE/"riscontro.json",experiment["recompositionReportSha256"]))
    residuals=json.loads(checked(base/"BKL046-NGC288-Residui-Gaia-Distribuzione-20261207"/"riscontro.json",
                                 experiment["residualResultSha256"]))
    wcs=json.loads(checked(base/"BKL046-NGC288-Ancore-Gaia-Profondita-DQ-20261207"/"riscontro-wcs.json",
                            experiment["wcsResultSha256"]))
    chip_id={(row["root"],row["chip"]):tuple(map(tuple,row["alternatives"]["unchangedWcs"]["coefficients"]))
             for row in wcs["shortFits"]}
    offset_sets={}
    for row in residuals["groupedByExposureChip"]:
        identity=(row["exposure"],row["chip"])
        offset_sets[chip_id[identity]]=(identity,{
            "tileMedians":[(f"tile:{x['tileXY'][0]},{x['tileXY'][1]}",x["medianResidualPx"])
                            for x in row["tileMedians"]],
            "directionalRepresentatives":[(f"sector:{x['sector']}",x["observedRepresentativePx"])
                                          for x in row["sectors"]]})
    if len(offset_sets)!=4 or residuals["heldAnchors"]!=1327 or not residuals["publishedFitReproduced"]:
        raise ValueError("Unexpected Gaia residual coverage")

    runner=runpy.run_path(str(code))["main"]
    original=runner.__globals__["evaluate"]
    decision=runner.__globals__["decision"]
    diagnostics=[]

    def audit(long, donor, ref, geometry, trail, plan, method, ring, y, x, np):
        nominal=original(long,donor,ref,geometry,trail,plan,method,ring,y,x,np)
        trial=dict(nominalStatus=nominal["status"])
        diagnostics.append(trial)
        if nominal["status"]!="MEASURED":
            return nominal
        nominal_choice=nominal["decision"]["choice"]
        identity, sets=offset_sets[tuple(map(tuple,donor["coeff"].tolist()))]
        trial.update(nominalChoice=nominal_choice,donorChip=identity[1],scenarios={})
        a,b,truth=(p["stamp"] for p in (long,donor,ref))
        sky=ring & a["good"] & b["good"]
        short=np.where(b["good"],b["pixels"]-np.median(b["pixels"][sky]),np.nan)
        direct=np.where((a["good"]|trail)&a["valid"],a["pixels"]-np.median(a["pixels"][sky]),np.nan)
        ref_sky=ring & a["good"] & truth["good"]
        ref_rate=np.where(truth["good"],truth["pixels"]-np.median(truth["pixels"][ref_sky]),np.nan)
        rx,ry=geometry[1]
        expected=method["shifted"](ref_rate,ry-y,rx-x,y,x,np)
        dx0,dy0=geometry[0]
        aperture=np.hypot(y,x)<=plan["apertureRadiusPx"]
        base_support=aperture&np.isfinite(direct)&np.isfinite(expected)
        sy,sx=np.nonzero(trail)
        dist=np.min(np.hypot(y[...,None]-(sy-30),x[...,None]-(sx-30)),axis=2)
        def weights(width):
            if width=="direct":
                return np.zeros_like(dist)
            if int(width)==0:
                return trail.astype(float)
            return .5*(1+np.cos(np.pi*np.minimum(dist/int(width),1.)))
        weights_by_mode={"fixedThree":weights("3"),"frozenSelected":weights(nominal_choice)}
        pairs=((np.s_[1:,:],np.s_[:-1,:]),(np.s_[:,1:],np.s_[:,:-1]))
        for scenario in experiment["scenarios"]:
            shifts=[("nominal",[0.,0.]),*sets[scenario]]
            visible=base_support.copy()
            sampled=[]
            for label,(dx,dy) in shifts:
                moved=(dx0+dx,dy0+dy)
                frame=method["shifted"](short,moved[1]-y,moved[0]-x,y,x,np)
                visible&=np.isfinite(frame)
                chosen,_=decision(long,donor,moved,trail,aperture,plan,method,ring,y,x,np)
                sampled.append((label,[dx,dy],frame,chosen.get("choice",chosen["status"])))
            panel=dict(commonPixels=int(visible.sum()),testedVectors=len(shifts)-1,
                       changedChoices=sum(chosen!=nominal_choice for _,_,_,chosen in sampled[1:]))
            trial["scenarios"][scenario]=panel
            if visible.sum()<plan["minApertureSupport"]*aperture.sum() or not np.all(visible[trail]):
                panel["status"]="COMMON_SUPPORT_INSUFFICIENT"
                continue
            target=float(expected[visible].sum())
            if target<=0:
                raise ValueError("Nonpositive fixed reference")
            links=[(q,r,(trail[q]!=trail[r]) & visible[q] & visible[r]) for q,r in pairs]
            def metrics(frame):
                residual=frame-expected
                delta=np.concatenate([(residual[q]-residual[r])[take] for q,r,take in links])
                if not len(delta):
                    raise ValueError("No mask edges on common support")
                return dict(errorPct=float(100*(frame[visible].sum()/target-1)),
                            boundaryRms=float(np.sqrt(np.mean(delta**2))))
            panel.update(status="MEASURED",direct=metrics(direct),results=[])
            for label,offset,frame,choice in sampled:
                values={mode:metrics(np.where(wt>0,(1-wt)*direct+wt*frame,direct))
                        for mode,wt in weights_by_mode.items()}
                panel["results"].append(dict(label=label,offsetPx=offset,donorOnlyChoice=choice,**values))
        trial["donorExposureFromFit"]=identity[0]
        return nominal

    runner.__globals__["evaluate"]=audit
    reproduced=runner(base)
    if json.loads(json.dumps(reproduced))!=previous or len(diagnostics)!=164:
        raise ValueError("Original donor-only protocol did not reproduce")
    cursor=iter(diagnostics)
    for row in reproduced["records"]:
        for old in row.get("trials",[]):
            entry=next(cursor)
            if entry.get("donorExposureFromFit",old["donor"])!=old["donor"]:
                raise ValueError("Donor residual set misidentified")
            entry.update(root=row["root"],source=row["source"],donor=old["donor"],reference=old["reference"],
                         skyAnnulusPx=old["skyAnnulusPx"])
    summary={}
    np=sys.modules["numpy"]
    threshold=experiment["photometricLimitAbsPct"]
    for scenario in experiment["scenarios"]:
        panels=[row["scenarios"][scenario] for row in diagnostics if "scenarios" in row]
        measured=[panel for panel in panels if panel["status"]=="MEASURED"]
        total_shifts=sum(panel["testedVectors"] for panel in measured)
        item=dict(nominalCases=len(panels),measuredCases=len(measured),unsupportedCases=len(panels)-len(measured),
                  numericalStressCases=total_shifts,
                  measuredCasesWithChoiceChange=sum(panel["changedChoices"]>0 for panel in measured))
        if measured:
            for name in ("direct","fixedThree","frozenSelected"):
                def nominal(panel):
                    return panel["direct"] if name=="direct" else panel["results"][0][name]
                def worst_error(panel):
                    return abs(panel["direct"]["errorPct"]) if name=="direct" else max(
                        abs(row[name]["errorPct"]) for row in panel["results"])
                def worst_edge(panel):
                    return panel["direct"]["boundaryRms"] if name=="direct" else max(
                        row[name]["boundaryRms"] for row in panel["results"])
                item[name]=dict(medianNominalAbsFluxErrorPct=float(np.median(
                    [abs(nominal(p)["errorPct"]) for p in measured])),
                    medianWorstAbsFluxErrorPct=float(np.median([worst_error(p) for p in measured])),
                    casesWithinFivePctForAllShifts=sum(worst_error(p)<=threshold for p in measured),
                    medianNominalBoundaryRms=float(np.median([nominal(p)["boundaryRms"] for p in measured])),
                    medianWorstBoundaryRms=float(np.median([worst_edge(p) for p in measured])))
        summary[scenario]=item
    return dict(schema="BKL046_NGC288_EMPIRICAL_DONOR_SHIFT_RESULT_V1",protocolSha256=PIN,baselineReproduced=True,
                nominalStatuses=dict(Counter(r["nominalStatus"] for r in diagnostics)),summary=summary,
                trials=diagnostics,scientificClosures=0,nativeExecutions=0)

if __name__=="__main__":
    base,protocol,out=map(Path,sys.argv[1:])
    report=main(base,protocol)
    with out.open("x",encoding="utf-8",newline="\n") as stream:
        json.dump(report,stream,sort_keys=True,indent=2,allow_nan=False)
        stream.write("\n")
