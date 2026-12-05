from hashlib import sha256
import json
from math import erf, pi, sqrt
from pathlib import Path
import sys


ENGINE_PIN="b5c440a116b84fac9acaa294ba7bcd6eb250957ff5a032954e03ad29c0351814"
BASELINE_PIN="b0a7b9c3ffdd72d8127c6d741243791275083ccc0d811885a1711c90b96c76e4"
PROTOCOL_PIN="5a7a70de8961877c3822ceb55666608fa68223f0a9209638e05d57547dc6024c"
M8_WIDTHS_PIN="6b0af19c12ba9719eb0fb9fc5320b66fac1bbad790593559e7e49b40d96a87f3"
PEAKS=(500.,30000.)
SIGMA=.70


def pinned(path,pin):
    raw=Path(path).read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Frozen source differs: {Path(path).name}")
    return raw


def pixels(np,x,y,peak,sigma):
    def axis(grid):
        divisor=sqrt(2)*sigma
        return sqrt(pi/2)*sigma*np.asarray([erf((value+.5)/divisor)-erf((value-.5)/divisor) for value in grid])
    return peak*np.outer(axis(y),axis(x))


def main():
    directory,physical,packages,dll=map(Path,sys.argv[1:])
    root=physical/"BKL046-CFA-IC1805-risoluzione-v1"
    engine=root/"match_heart_radius.py"
    source=pinned(engine,ENGINE_PIN).decode("utf-8-sig")
    baseline=json.loads(pinned(root/"riscontro.json",BASELINE_PIN))
    pinned(root/"protocollo.json",PROTOCOL_PIN)
    transfer=json.loads(pinned(physical/"BKL046-CFA-M8-M20-risoluzione-v1"/"riscontro.json",M8_WIDTHS_PIN))
    widths={label:result["sigmaPx"] for label,result in transfer["results"].items()}
    replay,token,_=source.partition('with out.open("xb") as f:')
    if not token:
        raise ValueError("Frozen write boundary differs")

    def change(before,after):
        nonlocal replay
        if replay.count(before)!=1:
            raise ValueError("Frozen checkpoint differs")
        replay=replay.replace(before,after)

    change('with ZipFile(archive) as z:\n    dark=calibration(z,"darks")','''
targets={j for j,key in enumerate(ids) if stellar["referenceTiles"][key][1] not in p["fitTileRows"]}
inj=np.zeros((len(peaks),2,*stack.shape),dtype=float)
masked=np.zeros((len(peaks),len(ids),len(labels)),dtype=int)
with ZipFile(archive) as z:
    dark=calibration(z,"darks")'''.lstrip())
    change('                stack[j,channel,2,half]+=interpolate(a,b,v,ax,ay,cx+points,cy+points)', '''
                stack[j,channel,2,half]+=interpolate(a,b,v,ax,ay,cx+points,cy+points)
                if j in targets:
                    phase=pixel_integral(np,ax-ref[j,0],ay-ref[j,1],1.,probe_sigma)
                    raw_samples=data[k,oy::2,ox::2]
                    response_a,response_b=flat[:,q,oy::2,ox::2]
                    for s,peak in enumerate(peaks):
                        signal=peak*phase
                        raw_increment=signal*response_a
                        other_signal=raw_increment/response_b
                        adaptive=v&((raw_samples+raw_increment)<p["saturated"])
                        masked[s,j,channel]+=np.count_nonzero(v&~adaptive)
                        for variant,mask in enumerate((v,adaptive)):
                            for m,width in enumerate(p["widths"]):
                                inj[s,variant,j,channel,m,half]+=deposit(
                                    a+signal,b+other_signal,mask,ax,ay,cx+points,cy+points,width)
                            inj[s,variant,j,channel,2,half]+=interpolate(
                                a+signal,b+other_signal,mask,ax,ay,cx+points,cy+points)
'''.strip("\n"))
    change('        fits_by_method.append(min(sigmas,key=objective))',
           '        fits_by_method.append(frozen_widths[label][m])')

    parameters=[root,*[physical/f"BKL046-CFA-IC1805-{suffix}" for suffix in
                ("v1","stelle-v1","verdi-v1","copertura-v1")],
                physical/"BKL046-CFA-M8-M20-interpolazione-v1"/"compare.py",
                physical/"BKL046-CFA-IC1805-v1"/"rawpy-wheel",dll,packages,directory/"unused.json"]
    saved=sys.argv
    scope=dict(__file__=str(engine),peaks=PEAKS,probe_sigma=SIGMA,pixel_integral=pixels,frozen_widths=widths)
    try:
        sys.argv=[str(value) for value in (engine,*parameters)]
        exec(compile(replay,str(engine),"exec"),scope)
    finally:
        sys.argv=saved
    if json.loads(json.dumps(scope["report"]))!=baseline:
        raise ValueError("Unmodified historical baseline differs")
    np=scope["np"]
    stacks,inj,masked=scope["stack"],scope["inj"],scope["masked"]
    points=scope["points"]
    xx,yy=np.meshgrid(points,points)
    methods=("bilinear","drop1Matched","drop07Matched")
    rows=[]
    for j in sorted(scope["targets"]):
        center=scope["ref"][j]-scope["grid"][j]
        rr=np.hypot(xx-center[0],yy-center[1])
        area=rr<=8
        outer=(rr>=9)&(rr<=13)
        for c,label in enumerate(scope["labels"]):
            before=stacks[j,c].sum(axis=1)
            for s,peak in enumerate(PEAKS):
                variants=inj[s,:,j,c].sum(axis=2)
                np.testing.assert_array_equal(before[:,0],variants[0,:,0])
                valid=(variants[:,:,0]>scope["p"]["weightMin"])
                before_valid=before[:,0]>scope["p"]["weightMin"]
                shared=scope["erode"](before_valid.all(axis=0)&valid[1].all(axis=0))
                row=dict(star=int(scope["ids"][j]),parity=label,peak=peak,
                         maskedSamples=int(masked[s,j,c]),apertureCoverage=float((area&shared).sum()/area.sum()),
                         backgroundCoverage=float((outer&shared).sum()/outer.sum()))
                rows.append(row)
                if min(row["apertureCoverage"],row["backgroundCoverage"])<.9:
                    row["status"]="INCOMPLETE_COMMON_SUPPORT"
                    continue
                pre=np.full_like(before[:,1],np.nan)
                np.divide(before[:,1],before[:,0],out=pre,where=before_valid)
                data=np.full_like(variants[:,:,1],np.nan)
                # Compare calibration A only; added raw samples use its flat response.
                np.divide(variants[:,:,1],variants[:,:,0],out=data,where=valid)
                if row["maskedSamples"]==0:
                    np.testing.assert_array_equal(variants[0],variants[1])
                difference=data-pre[None,:,:,:]
                ideal=pixels(np,points-center[0],points-center[1],peak,SIGMA)
                used=area&shared
                ann=outer&shared
                expectation=float(np.sum(ideal[used]-np.median(ideal[ann])))
                report={}
                for variant in (0,1):
                    added=difference[variant]
                    maps=[added[2],*(scope["smooth"](added[k],scope["kernel"](width))
                                      for k,width in enumerate(widths[label]))]
                    report[("fixed","recomputed")[variant]]={
                          method:float(np.sum(image[used]-np.median(image[ann]))/expectation)
                          for method,image in zip(methods,maps,strict=True)
                    }
                row.update(status="MEASURED",fractions=report)
    summary=[]
    for peak in PEAKS:
        all_rows=[r for r in rows if r["peak"]==peak]
        group=[r for r in all_rows if r["status"]=="MEASURED"]
        need_changed=[r for r in group if r["maskedSamples"]]
        summary.append(dict(peak=peak,cases=len(all_rows),measured=len(group),
            newlyMaskedCases=sum(r["maskedSamples"]>0 for r in all_rows),
            newlyMaskedSamples=sum(r["maskedSamples"] for r in all_rows),
            measuredChangedMask=len(need_changed),
            methods={method:dict(fixedMedian=float(np.median([r["fractions"]["fixed"][method] for r in group])),
                       recomputedMedian=float(np.median([r["fractions"]["recomputed"][method] for r in group])),
                       medianDifferencePoints=float(100*np.median(
                           [r["fractions"]["recomputed"][method]-r["fractions"]["fixed"][method] for r in group])))
                     for method in methods} if group else {}))
    report=dict(schema="BKL046_IC1805_CFA_ADAPTIVE_SATURATION_MASK_INJECTION_V1",
        baselineMatched=True,rawThresholdAdu=scope["p"]["saturated"],sigmaPixels=SIGMA,apertureRadiusPixels=8,
        calibration="A",fixedMaskUsesCounterfactualUnclippedSamples=True,simulatesBlooming=False,
        summary=summary,rows=rows,nativeExecutions=0,scientificClosures=0)
    with (directory/"riscontro.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()


