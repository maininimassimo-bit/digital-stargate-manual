from collections import defaultdict
from hashlib import sha256
import json
from math import erf, pi, sqrt
from pathlib import Path
import sys


REPLAY_PIN="b3f5ab1fd89ece3868d73f7e0349bd3724f30db9e9dca2178ac3f161c02fde11"
POINT_PIN="bfa22ef4f9b11c231ee7a8047b4e634796379ca9a70a63e6552310adc735c929"


def read(path,pin):
    raw=Path(path).read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Frozen input differs: {Path(path).name}")
    return raw


def pixel_gaussian(np,x,y,peak,sigma):
    def axis(centers):
        divisor=sqrt(2)*sigma
        return sqrt(pi/2)*sigma*np.asarray([
            erf((c+.5)/divisor)-erf((c-.5)/divisor) for c in centers
        ])
    return peak*np.outer(axis(y),axis(x))


def point_comparison(report, previous, np):
    def key(row):
        return tuple(row[k] for k in ("star","parity","calibration","sigmaPixels","radiusPixels"))

    left={key(row):row for row in previous["rows"]}
    right={key(row):row for row in report["rows"]}
    if left.keys()!=right.keys() or len(left)!=len(previous["rows"]) or len(right)!=len(report["rows"]):
        raise ValueError("The paired observation keys differ")
    groups=defaultdict(list)
    for k,item in right.items():
        old=left[k]
        if any(old[field]!=item[field] for field in ("status","apertureCoverage","backgroundCoverage")):
            raise ValueError("Paired measurement support changed")
        if item["status"]!="MEASURED":
            continue
        for method,value in item["recoveredFractions"].items():
            groups[(item["sigmaPixels"],item["radiusPixels"],method)].append(
                (item["star"],old["recoveredFractions"][method],value))
    rng=np.random.default_rng(32894)
    rows=[]
    for (sigma,radius,method),values in sorted(groups.items()):
        tracks=sorted({star for star,_,_ in values})
        samples=np.array([(a,b) for _,a,b in values])
        cohorts=[np.asarray([(a,b) for key,a,b in values if key==star]) for star in tracks]
        if len(tracks)!=32 or any(len(group)!=8 for group in cohorts):
            raise ValueError("Shared stellar groups differ")
        cohort=np.asarray(cohorts)
        simulated=rng.integers(len(tracks),size=(2048,len(tracks)))
        picked=cohort[simulated].reshape(len(simulated),-1,2)
        reduction=np.quantile(abs(picked[:,:,0]-1),.9,axis=1)-np.quantile(abs(picked[:,:,1]-1),.9,axis=1)
        p90=np.quantile(abs(samples-1),.9,axis=0)
        rows.append(dict(sigmaPixels=sigma,radiusPixels=radius,method=method,paired=len(values),tracks=len(tracks),
            p90AbsoluteFluxErrorPercentagePoints=(100*p90).tolist(),
            p90ErrorReductionPercentagePoints=float(100*(p90[0]-p90[1])),
            clusterResamplingP025P975Points=(100*np.quantile(reduction,[.025,.975])).tolist()))
    return dict(order=["pointSampled","integratedOverUnitSquare"],resamplingMode="wholeStarTracks",
                resamples=2048,sourcePointReceiptSha256=POINT_PIN,rows=rows)


def main():
    directory,physical,packages,dll=map(Path,sys.argv[1:])
    prior=physical/"BKL046-CFA-IC1805-iniezione-prima-ricampionamento-20261203"
    point=json.loads(read(prior/"riscontro.json",POINT_PIN))
    source=read(prior/"verifica.py",REPLAY_PIN).decode("utf-8-sig").replace("\r\n","\n")

    def change(before,after):
        nonlocal source
        if source.count(before)!=1:
            raise ValueError("Frozen experiment checkpoint differs")
        source=source.replace(before,after)

    change("    stack,injected=scope",'''    test_grid=np.arange(-30,31)+.17
    for sigma in SIGMAS:
        integral=pixel_gaussian(np,test_grid,test_grid,PEAK_ADU,sigma)
        np.testing.assert_allclose(integral.sum(),2*pi*PEAK_ADU*sigma**2,rtol=1e-13)
    stack,injected=scope''')
    change('                    radii_squared=(ay[:,None]-ref[j,1])**2+(ax[None,:]-ref[j,0])**2\n','')
    change('                        signal=probe_peak*np.exp(-radii_squared/(2*sigma*sigma))',
           '                        signal=pixel_gaussian(np,ax-ref[j,0],ay-ref[j,1],probe_peak,sigma)')
    change('                ideal=PEAK_ADU*np.exp(-sample_radii**2/(2*sigma*sigma))',
           '                ideal=pixel_gaussian(np,points-center[0],points-center[1],PEAK_ADU,sigma)')
    change('probe_widths=SIGMAS,probe_peak=PEAK_ADU,frozen_widths=widths)',
           'probe_widths=SIGMAS,probe_peak=PEAK_ADU,frozen_widths=widths,pixel_gaussian=pixel_gaussian)')
    change('BKL046_IC1805_PRE_RESAMPLING_FLUX_INJECTION_V1','BKL046_IC1805_PIXEL_INTEGRATED_FLUX_INJECTION_V1')
    change('idealPointSampledNativeGrid=True','idealPixelIntegratedNativeGrid=True')
    change('    with (directory/"riscontro.json").open("x",encoding="utf-8",newline="\\n") as out:',
           '    report["pairedPointComparison"]=point_comparison(report,point_report,np)\n'
           '    with (directory/"riscontro.json").open("x",encoding="utf-8",newline="\\n") as out:')
    namespace=dict(__name__="__main__",__file__=str(prior/"verifica.py"),pixel_gaussian=pixel_gaussian,
                   point_comparison=point_comparison,point_report=point,pi=pi)
    exec(compile(source,str(prior/"verifica.py"),"exec"),namespace)


if __name__=="__main__":
    main()

