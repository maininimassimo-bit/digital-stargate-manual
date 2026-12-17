from hashlib import sha256
import json
from pathlib import Path
import sys


ENGINE_PIN="b5c440a116b84fac9acaa294ba7bcd6eb250957ff5a032954e03ad29c0351814"
BASELINE_PIN="b0a7b9c3ffdd72d8127c6d741243791275083ccc0d811885a1711c90b96c76e4"
PROTOCOL_PIN="5a7a70de8961877c3822ceb55666608fa68223f0a9209638e05d57547dc6024c"
M8_WIDTHS_PIN="6b0af19c12ba9719eb0fb9fc5320b66fac1bbad790593559e7e49b40d96a87f3"
SIGMAS=(.70,1.40,2.40)
PEAK_ADU=500.


def checked(path,pin):
    content=Path(path).read_bytes()
    if sha256(content).hexdigest()!=pin:
        raise ValueError(f"Frozen source differs: {Path(path).name}")
    return content


def main():
    directory,physical,packages,dll=map(Path,sys.argv[1:])
    root=physical/"BKL046-CFA-IC1805-risoluzione-v1"
    engine=root/"match_heart_radius.py"
    source=checked(engine,ENGINE_PIN).decode("utf-8-sig")
    baseline=json.loads(checked(root/"riscontro.json",BASELINE_PIN))
    checked(root/"protocollo.json",PROTOCOL_PIN)
    transfer=json.loads(checked(physical/"BKL046-CFA-M8-M20-risoluzione-v1"/"riscontro.json",M8_WIDTHS_PIN))
    widths={label:result["sigmaPx"] for label,result in transfer["results"].items()}
    replay,token,_=source.partition('with out.open("xb") as f:')
    if not token:
        raise ValueError("Frozen write boundary differs")

    def add_once(needle, replacement):
        nonlocal replay
        if replay.count(needle)!=1:
            raise ValueError(f"Frozen replay checkpoint differs: {needle}")
        replay=replay.replace(needle,replacement)

    add_once('with ZipFile(archive) as z:\n    dark=calibration(z,"darks")',
             'injected=np.zeros((len(probe_widths),*stack.shape),dtype=float)\nwith ZipFile(archive) as z:\n    dark=calibration(z,"darks")')
    add_once('                stack[j,channel,2,half]+=interpolate(a,b,v,ax,ay,cx+points,cy+points)',
        '''                stack[j,channel,2,half]+=interpolate(a,b,v,ax,ay,cx+points,cy+points)
                if j in held_out_stars:
                    radii_squared=(ay[:,None]-ref[j,1])**2+(ax[None,:]-ref[j,0])**2
                    for index,sigma in enumerate(probe_widths):
                        signal=probe_peak*np.exp(-radii_squared/(2*sigma*sigma))
                        for m,width in enumerate(p["widths"]):
                            injected[index,j,channel,m,half]+=deposit(a+signal,b+signal,v,ax,ay,cx+points,cy+points,width)
                        injected[index,j,channel,2,half]+=interpolate(a+signal,b+signal,v,ax,ay,cx+points,cy+points)''')
    add_once('with ZipFile(archive) as z:\n    dark=calibration(z,"darks")',
        '''held_out_stars={j for j,key in enumerate(ids) if stellar["referenceTiles"][key][1] not in p["fitTileRows"]}
with ZipFile(archive) as z:
    dark=calibration(z,"darks")''')
    add_once('        fits_by_method.append(min(sigmas,key=objective))',
             '        fits_by_method.append(frozen_widths[label][m])')

    parameters=[root,*[physical/f"BKL046-CFA-IC1805-{suffix}" for suffix in
             ("v1","stelle-v1","verdi-v1","copertura-v1")],
             physical/"BKL046-CFA-M8-M20-interpolazione-v1"/"compare.py",
             physical/"BKL046-CFA-IC1805-v1"/"rawpy-wheel",dll,packages,directory/"unused.json"]
    saved=sys.argv
    scope=dict(__file__=str(engine),probe_widths=SIGMAS,probe_peak=PEAK_ADU,frozen_widths=widths)
    try:
        sys.argv=[str(value) for value in (engine,*parameters)]
        exec(compile(replay,str(engine),"exec"),scope)
    finally:
        sys.argv=saved
    if json.loads(json.dumps(scope["report"]))!=baseline:
        raise ValueError("Historical baseline replay differs")
    np=scope["np"]
    stack,injected=scope["stack"],scope["injected"]
    stars=scope["held_out_stars"]
    full_ok,common=scope["full_ok"],scope["full_common"]
    points=scope["points"]
    xx,yy=np.meshgrid(points,points)
    expected_methods=("bilinear","drop1Matched","drop07Matched")
    rows=[]
    for j in sorted(stars):
        center=scope["ref"][j]-scope["grid"][j]
        sample_radii=np.hypot(xx-center[0],yy-center[1])
        for c,label in enumerate(scope["labels"]):
            old=stack[j,c].sum(axis=1)
            for i,sigma in enumerate(SIGMAS):
                with_source=injected[i,j,c].sum(axis=1)
                np.testing.assert_array_equal(with_source[:,0],old[:,0])
                # Fixed validity and weights isolate reconstruction from detection and masking.
                added=np.full_like(old[:,1:],np.nan)
                np.divide(with_source[:,1:]-old[:,1:],old[:,0:1],out=added,
                          where=full_ok[j,c,:,None,:,:])
                ideal=PEAK_ADU*np.exp(-sample_radii**2/(2*sigma*sigma))
                annulus=(sample_radii>=9)&(sample_radii<=13)
                background=annulus&common[j,c]
                for cal in (0,1):
                    recon=[added[2,cal],*(scope["smooth"](added[k,cal],scope["kernel"](width))
                                           for k,width in enumerate(widths[label]))]
                    for radius in (6,8):
                        mask=sample_radii<=radius
                        used=mask&common[j,c]
                        row=dict(star=int(scope["ids"][j]),parity=label,calibration=cal,sigmaPixels=sigma,
                                 radiusPixels=radius,apertureCoverage=float(used.sum()/mask.sum()),
                                 backgroundCoverage=float(background.sum()/annulus.sum()))
                        rows.append(row)
                        if min(row["apertureCoverage"],row["backgroundCoverage"])<.9:
                            row["status"]="INCOMPLETE_COMMON_SUPPORT"
                            continue
                        expectation=float(np.sum(ideal[used]-np.median(ideal[background])))
                        ratios={}
                        for method,image in zip(expected_methods,recon,strict=True):
                            if not np.isfinite(image[used|background]).all():
                                raise ValueError("Supported reconstructed injection is nonfinite")
                            ratios[method]=float(np.sum(image[used]-np.median(image[background]))/expectation)
                        row.update(status="MEASURED",idealFlux=expectation,recoveredFractions=ratios)
    summary=[]
    for sigma in SIGMAS:
        for radius in (6,8):
            group=[r for r in rows if r["sigmaPixels"]==sigma and r["radiusPixels"]==radius and r["status"]=="MEASURED"]
            measures={}
            for method in expected_methods:
                v=np.asarray([r["recoveredFractions"][method] for r in group])
                measures[method]=dict(median=float(np.median(v)),p05=float(np.quantile(v,.05)),p95=float(np.quantile(v,.95)))
            summary.append(dict(sigmaPixels=sigma,radiusPixels=radius,accepted=len(group),measures=measures))
    report=dict(schema="BKL046_IC1805_PRE_RESAMPLING_FLUX_INJECTION_V1",baselineReplayed=True,
                frozenM8Widths=widths,amplitudeAdu=PEAK_ADU,afterCalibrationBeforeResampling=True,
                masksAndWeightsIdentical=True,idealPointSampledNativeGrid=True,
                heldOutFromKernelFit=True,rows=rows,summary=summary,nativeExecutions=0,scientificClosures=0)
    with (directory/"riscontro.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()

