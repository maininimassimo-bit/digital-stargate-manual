"""Cross the choice of native fill kernel with the final reciprocal PSF for SMP31."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np


ROOT = Path(__file__).parent.parent
FINAL = ROOT / "BKL046-DeMCELS-SMP31-PSF-empirica-ricostruzioni-20261206"
FILL = ROOT / "BKL046-DeMCELS-SMP31-riempimento-empirico-reale-20261206"
FITTED = ROOT / "BKL046-DeMCELS-SMP31-kernel-empirico-riempimento-20261206"
EMPIRICAL = ROOT / "BKL046-DeMCELS-SMP31-PSF-empirica-20261206"
PINS = {
    "finalCode":"f970628dfbed8e2f5aaf740547fc128d60c4eb25dcb00c40f9e5d09ae7143f9d",
    "finalReport":"5f4fdc21d104d3fef463d38d0ac99aed1477b8c5ec62ca6f8954fec6ad8ee86d",
    "fillCode":"868857afce26037628c389e82d627fc4487003391d3275994ad9c6523656c501",
    "fillReport":"4b4513ef8baab109c7d96c182b3ef93caa09e43cfc15c8e0094dec019f859565",
    "kernelReport":"88cce486779a80e023889da2f95baf540b3d2e50056eccb7c85218edd58aded2",
    "empiricalCode":"a779c92753f5c9d5a1e433e5ed18cb8e5024b6ce7a282683566c06447fb986d1",
}
FAMILIES = ("gaussian","empirical")
METRICS = ("scaledRmsOverReference","shapeOnlyRmsOverReference",
           "signedFluxDifferenceOverReference","absolutePixelDifferenceOverReference")


def read(path,key):
    val=path.read_bytes()
    if sha256(val).hexdigest()!=PINS[key]:
        raise ValueError(f"{path.name}: fingerprint differs")
    return val


def scope(path,src):
    ctx={"__name__":"pinned_code","__file__":str(path)}
    exec(compile(src,str(path),"exec"),ctx)
    return ctx


def amend(source, old, new):
    assert source.count(old)==1,old
    return source.replace(old,new)


def calculate(a,b,weights):
    src,dst=a[weights],b[weights]
    sf,df=float(src.sum()),float(dst.sum())
    assert min(sf,df)>0
    return dict(
        scaledRmsOverReference=float(np.linalg.norm(src-dst)/np.linalg.norm(dst)),
        shapeOnlyRmsOverReference=float(np.linalg.norm(src/sf-dst/df)/np.linalg.norm(dst/df)),
        signedFluxDifferenceOverReference=sf/df-1,
        absolutePixelDifferenceOverReference=float(np.abs(src-dst).sum()/df),
    )


def run():
    code=FINAL / "verifica.py"
    source=read(code,"finalCode").decode("utf-8")
    oracle=json.loads(read(FINAL / "riscontro.json","finalReport"))
    fill=json.loads(read(FILL / "riscontro.json","fillReport"))
    training=json.loads(read(FITTED / "riscontro.json","kernelReport"))
    assert fill["evidence"]["kernelReport"]==PINS["kernelReport"]
    assert fill["originalIntegratedAndSpatialMeasurementsReproduced"]==oracle["archivedApertureSumsReproduced"]==51
    kernel={(c["long"],c["short"]):c for c in training["cases"]}
    direct={(c["long"],c["short"]):c["metrics"] for c in oracle["cases"]}
    assert kernel.keys()==direct.keys()=={(c["long"],c["short"]) for c in fill["cases"]} and len(direct)==17
    spatial=scope(FILL / "verifica.py",read(FILL / "verifica.py","fillCode"))
    emp=scope(EMPIRICAL / "verifica.py",read(EMPIRICAL / "verifica.py","empiricalCode"))
    step=training["tangentStepArcsec"]
    assert step==emp["STEP"]
    cases=[]
    source=amend(source,'mask["SOURCE"], restored["intensity"], proxy_value, support)',
                 'mask["SOURCE"], restored["intensity"], proxy_value, support, src, diff, mask_core, scale, g["kernel"], aligned_sky)')
    source=amend(source,'restored, gaussian_reference, support):',
                 'restored, gaussian_reference, support, src, diff, mask_core, scale, gaussian, aligned_sky):')
    needle='        result = comparison(a,b_scaled,kernels[long],kernels[proxy],1)'
    injected="""        alternate(long, short, target, project, point, sky, a, b_scaled, kernels[long],
                  kernels[proxy], src, diff, mask_core, scale, gaussian, aligned_sky)
"""
    source=amend(source,needle,injected+needle)
    analysis=scope(code,source)

    def alternate(long,short,target,project,point,sky,legacy,reference,long_psf,reference_psf,
                  src,diff,mask,scale,gaussian,aligned_sky):
        pre=dict(legacy=legacy)
        for tag,k in (("remappedGaussian",gaussian(diff/step**2)),
                      ("remappedEmpirical",np.asarray(kernel[long,short]["normalizedEmpiricalKernel"]))):
            mapped,_=spatial["map_kernel"](k,src["wcs"],point,step)
            convolved=spatial["convolve"](src,mapped)
            data,support=project(target | {"sky":aligned_sky},convolved)
            fill=mask&support
            valid=target["valid"]|fill
            merged=np.where(target["valid"],target["intensity"],np.where(fill,data*scale,0))
            assert np.array_equal(merged[target["valid"]],target["intensity"][target["valid"]])
            pre[tag]=project({"sky":sky},target | {"intensity":merged,"valid":valid})
        matched_ref={tag:emp["broaden"](reference,long_psf[tag]) for tag in FAMILIES}
        matched={stage:{tag:emp["broaden"](stamp,reference_psf[tag]) for tag in FAMILIES}
                 for stage,stamp in pre.items()}
        common=np.logical_and.reduce([row[1] for row in matched_ref.values()] +
                                     [row[1] for stage in matched.values() for row in stage.values()])
        aperture=emp["R"]<=2.5
        use=common&aperture
        assert use.sum()>=.995*aperture.sum()
        outcomes={k:{p:calculate(row[0],matched_ref[p][0],use) for p,row in stage.items()}
                  for k,stage in matched.items()}
        for p in FAMILIES:
            for m in METRICS[:-1]:
                assert abs(outcomes["legacy"][p][m]-direct[long,short][p][m])<1e-12
        cases.append(dict(long=long,short=short,pixels=int(use.sum()),metrics=outcomes))

    analysis["alternate"]=alternate
    replay=analysis["run"]()
    assert len(cases)==len(replay["cases"])==17
    summary={}
    for fill_method in ("legacy","remappedGaussian","remappedEmpirical"):
        summary[fill_method]={}
        for psf in FAMILIES:
            rows=[c["metrics"][fill_method][psf] for c in cases]
            summary[fill_method][psf]=dict(
                rmsMedian=float(np.median([r["scaledRmsOverReference"] for r in rows])),
                shapeRmsMedian=float(np.median([r["shapeOnlyRmsOverReference"] for r in rows])),
                absoluteFluxErrorMedian=float(np.median([abs(r["signedFluxDifferenceOverReference"]) for r in rows])),
                absolutePixelDifferenceMedian=float(np.median([r["absolutePixelDifferenceOverReference"] for r in rows])),
                jointApertureAndPixelWithinFivePercent=sum(
                    abs(r["signedFluxDifferenceOverReference"])<=.05 and
                    r["absolutePixelDifferenceOverReference"]<=.05 for r in rows),
            )
    contrasts={}
    for m in METRICS:
        values=[]
        for c in cases:
            r=c["metrics"]
            def v(a,b):
                return abs(r[a][b][m])
            values.append((v("remappedEmpirical","empirical")-v("remappedGaussian","empirical"))-
                          (v("remappedEmpirical","gaussian")-v("remappedGaussian","gaussian")))
        contrasts[m]=dict(median=float(np.median(values)), minimum=min(values), maximum=max(values))
    return dict(schema="BKL046_SMP31_DQ_FILL_AND_FINAL_PSF_FACTORIAL_V1", evidence=PINS,
                bothPriorReciprocalComparisonFamiliesReproduced=True, restoredApertureSumsReproduced=51,
                fixedSupportForSixBranches=True, sameExposureGroundTruthAvailable=False,
                scientificClosure=False, summary=summary, pairedInteractions=contrasts,cases=cases)


if __name__=="__main__":
    result=run()
    with Path(sys.argv[1]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")

