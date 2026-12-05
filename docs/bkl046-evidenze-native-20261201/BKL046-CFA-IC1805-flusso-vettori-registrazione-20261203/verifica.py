from collections import defaultdict
from hashlib import sha256
import json
from math import erf, pi, sqrt
from pathlib import Path
import sys


ENGINE="b5c440a116b84fac9acaa294ba7bcd6eb250957ff5a032954e03ad29c0351814"
BASELINE="b0a7b9c3ffdd72d8127c6d741243791275083ccc0d811885a1711c90b96c76e4"
PROTOCOL="5a7a70de8961877c3822ceb55666608fa68223f0a9209638e05d57547dc6024c"
M8="6b0af19c12ba9719eb0fb9fc5320b66fac1bbad790593559e7e49b40d96a87f3"
VECTORS="be03d95e8577283c2f09495ec56f5ee86576a6daa08eab5226e00c757f389cfd"
SIGMA=.70
PEAK=500.
DIRECTIONS=(0,1,-1)


def pinned(path,pin):
    raw=Path(path).read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Frozen input differs: {Path(path).name}")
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
    source=pinned(engine,ENGINE).decode("utf-8-sig")
    baseline=json.loads(pinned(root/"riscontro.json",BASELINE))
    pinned(root/"protocollo.json",PROTOCOL)
    transfer=json.loads(pinned(physical/"BKL046-CFA-M8-M20-risoluzione-v1"/"riscontro.json",M8))
    widths={label:result["sigmaPx"] for label,result in transfer["results"].items()}
    obs=json.loads(pinned(physical/"BKL046-CFA-IC1805-Gaia-predicibilita-20261203"/"vettori.json",VECTORS))
    residual={(row["member"],row["starOrdinal"]):row["vectorsPx"][3] for row in obs}
    if len(residual)!=1123:
        raise ValueError("Frozen Gaia associations differ")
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
probes=np.zeros((len(directions),*stack.shape),dtype=float)
matched={}
with ZipFile(archive) as z:
    dark=calibration(z,"darks")'''.lstrip())
    change('                stack[j,channel,2,half]+=interpolate(a,b,v,ax,ay,cx+points,cy+points)', '''
                stack[j,channel,2,half]+=interpolate(a,b,v,ax,ay,cx+points,cy+points)
                key=(rec["member"],ids[j])
                if j in targets and key in measured_residual:
                    dx,dy=measured_residual[key]
                    if channel==0:
                        if key in matched:
                            raise ValueError("Duplicate archived registration association")
                        matched[key]=half
                    signal=pixel_integral(np,ax-ref[j,0],ay-ref[j,1],probe_peak,probe_sigma)
                    for variant,direction in enumerate(directions):
                        shifted_x=ax+direction*dx
                        shifted_y=ay+direction*dy
                        for m,width in enumerate(p["widths"]):
                            probes[variant,j,channel,m,half]+=deposit(
                                signal,signal,v,shifted_x,shifted_y,cx+points,cy+points,width)
                        probes[variant,j,channel,2,half]+=interpolate(
                            signal,signal,v,shifted_x,shifted_y,cx+points,cy+points)
'''.strip("\n"))
    change('        fits_by_method.append(min(sigmas,key=objective))',
           '        fits_by_method.append(frozen_widths[label][m])')

    parameters=[root,*[physical/f"BKL046-CFA-IC1805-{suffix}" for suffix in
                ("v1","stelle-v1","verdi-v1","copertura-v1")],
                physical/"BKL046-CFA-M8-M20-interpolazione-v1"/"compare.py",
                physical/"BKL046-CFA-IC1805-v1"/"rawpy-wheel",dll,packages,directory/"unused.json"]
    saved=sys.argv
    scope=dict(__file__=str(engine),directions=DIRECTIONS,probe_sigma=SIGMA,probe_peak=PEAK,
               pixel_integral=pixels,frozen_widths=widths,measured_residual=residual)
    try:
        sys.argv=[str(value) for value in (engine,*parameters)]
        exec(compile(replay,str(engine),"exec"),scope)
    finally:
        sys.argv=saved
    if json.loads(json.dumps(scope["report"]))!=baseline:
        raise ValueError("Unmodified historical baseline differs")
    matched=scope["matched"]
    if len(matched)!=619 or len({key[1] for key in matched})!=21 or len({key[0] for key in matched})!=38:
        raise ValueError("Archived pose and star intersection differs")
    count=defaultdict(set)
    for (_,star),half in matched.items():
        count[star].add(half)
    np=scope["np"]
    points=scope["points"]
    xx,yy=np.meshgrid(points,points)
    methods=("bilinear","drop1Matched","drop07Matched")
    rows=[]
    for j in sorted(scope["targets"]):
        star=scope["ids"][j]
        if count[star]!={0,1}:
            continue
        center=scope["ref"][j]-scope["grid"][j]
        rr=np.hypot(xx-center[0],yy-center[1])
        ring=(rr>=9)&(rr<=13)
        ideal=pixels(np,points-center[0],points-center[1],PEAK,SIGMA)
        for c,label in enumerate(scope["labels"]):
            full=scope["probes"][:,j,c].sum(axis=2)
            support=full[:,:,0]>scope["p"]["weightMin"]
            common=scope["erode"](support.all(axis=(0,1)))
            images=np.full_like(full[:,:,1],np.nan)
            np.divide(full[:,:,1],full[:,:,0],out=images,where=support)
            versions=[ [stack[2],*(scope["smooth"](stack[k],scope["kernel"](width))
                                    for k,width in enumerate(widths[label]))] for stack in images]
            sky=ring&common
            for radius in (2,6,8):
                region=rr<=radius
                used=region&common
                row=dict(star=int(star),parity=label,radiusPixels=radius,
                         apertureCoverage=float(used.sum()/region.sum()),
                         backgroundCoverage=float(sky.sum()/ring.sum()))
                rows.append(row)
                if min(row["apertureCoverage"],row["backgroundCoverage"])<.9:
                    row["status"]="INCOMPLETE_COMMON_SUPPORT"
                    continue
                truth=float(np.sum(ideal[used]-np.median(ideal[sky])))
                row.update(status="MEASURED",fractions={
                    method:[float(np.sum(version[i][used]-np.median(version[i][sky]))/truth)
                            for version in versions] for i,method in enumerate(methods)})
    summary=[]
    for radius in (2,6,8):
        group=[r for r in rows if r["radiusPixels"]==radius and r["status"]=="MEASURED"]
        measures={}
        for method in methods:
            a=np.asarray([r["fractions"][method] for r in group])
            effects=100*(a[:,1:]-a[:,:1])
            measures[method]=dict(medianNominal=float(np.median(a[:,0])),
                p90AbsChangePoints=np.quantile(abs(effects),.9,axis=0).tolist(),
                maxAbsChangePoints=np.max(abs(effects),axis=0).tolist(),
                medianChangePoints=np.median(effects,axis=0).tolist())
        summary.append(dict(radiusPixels=radius,measured=len(group),measures=measures))
    report=dict(schema="BKL046_IC1805_EMPIRICAL_VECTOR_FLUX_STRESS_V1",
         inputVectorSha256=VECTORS,vectorMeaning="archived detectorTarget residual used as perturbation, not an independent true error",
         compareDirections=DIRECTIONS,matchedAssociations=len(matched),matchedStars=21,
         apertures=[2,6,8],sigmaPixels=SIGMA,inputPeakAdu=PEAK,originalBaselineReproduced=True,
         methods=methods,summary=summary,rows=rows,nativeExecutions=0,scientificClosures=0)
    with (directory/"riscontro.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()

