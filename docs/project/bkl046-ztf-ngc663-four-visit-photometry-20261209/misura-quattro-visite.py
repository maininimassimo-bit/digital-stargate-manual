"""Run the frozen four-visit NGC 663 photometric comparison offline."""
import ast
from collections import Counter
from hashlib import sha256
import json
from math import log10
from pathlib import Path
from statistics import median
import sys

ROOT = Path(__file__).parent
PINS = {
    "coorte-r4.json":"216ad6fd995d7a315a8c1f1bd44c840bf2c9f66b9fccbcf916d92f7bbd07ecc9",
    "controlli.json":"7c43045bf37788e866771f87fe4ffc20e0de2737a30544f1d67028fc33634c7c",
    "prodotti-completi.json":"d6bb44f72c3f530bf522e790ce00fb17f7d5edffeef8ee28ebae86fdd414c40a",
    "preflight-completo.json":"85fdd8c789aabbc2303a68971d7efae142f4a7ca0c5ec063832e79082a9696a3",
    "riscontro-quattro-log.json":"3f2ef1b3b9c27872291b85821559475bc4ab4cf127690b149424100fe1d4e397",
}
DONORS = "af7774993c69efcbcbca5b33c4a4ccd5ce01bec40206fc9527c1a5011759de01"
HELPER = "c275b936b3c5851ae90bc9d7c881812987b47b1f6bf8c9d3717fc3fec83313ff"
WIDTHS = (0.9,1,1.1)
BANDS = ((2,6),(2,3),(3,4.5),(4.5,6))


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def psf_at_width(np, psf, width):
    if width == 1:
        return psf
    grid = np.arange(23)-11
    samples = grid/width
    first = np.stack([np.interp(samples,grid,row,left=0,right=0) for row in psf])
    second = np.stack([np.interp(samples,grid,row,left=0,right=0) for row in first.T]).T
    return second/second.sum()


def measure(np, science, mask, iw, mw, positions, kernels, shifted, axis, saturation, zp):
    ra, dec = np.asarray(positions).T
    x,y = iw.world_to_pixel_values(ra,dec)
    mx,my = mw.world_to_pixel_values(ra,dec)
    coords = np.array([x,y,mx,my])
    if not np.isfinite(coords).all():
        return dict(status="NONFINITE_WCS")
    center = np.rint(coords).astype(int)
    if np.max(abs((coords[:2]-center[:2])-(coords[2:]-center[2:])))>.02:
        return dict(status="MASK_GRID_MISMATCH")
    sx,sy,ux,uy = center
    for a,cx,cy in ((science,sx,sy),(mask,ux,uy)):
        if min(cx)<4 or min(cy)<4 or max(cx)+4>=a.shape[1] or max(cy)+4>=a.shape[0]:
            return dict(status="OUTSIDE")
    if any(np.any(mask[np.ix_(cy+axis,cx+axis)].astype(np.uint32) & (0xFFFFFFFF ^ 2050))
           for cx,cy in zip(ux,uy)):
        return dict(status="MASKED_PIXEL")
    left,bottom = int(min(sx))-4,int(min(sy))-4
    right,top = int(max(sx))+5,int(max(sy))+5
    support = np.zeros((top-bottom,right-left),dtype=bool)
    patches = [np.ix_(cy-bottom+axis,cx-left+axis) for cx,cy in zip(sx,sy)]
    for patch in patches:
        support[patch] = True
    pixels = science[bottom:top,left:right][support]
    if not np.isfinite(pixels).all() or pixels.max()>=.8*saturation:
        return dict(status="NONFINITE_OR_SATURATION")
    yy,xx = np.indices(support.shape)
    affine = [np.ones(support.shape),xx-xx.mean(),yy-yy.mean()]
    modes = {}
    for width,kernel in kernels.items():
        layers = []
        for patch,dx,dy in zip(patches,x-sx,y-sy,strict=True):
            layer = np.zeros(support.shape)
            try:
                layer[patch] = shifted(kernel,dx,dy)
            except ValueError as exc:
                if str(exc)!="Shifted PSF loses too much modeled flux":
                    raise
                return dict(status="PSF_MASS",width=width)
            layers.append(layer)
        design = np.stack([a[support] for a in (*layers,*affine)],axis=1)
        if np.linalg.matrix_rank(design)!=len(layers)+3:
            return dict(status="DESIGN_RANK",width=width)
        coef = (np.linalg.pinv(design) @ pixels)[:len(layers)]
        if np.any(coef<=0) or not np.isfinite(coef).all():
            return dict(status="NONPOSITIVE_FLUX",width=width)
        modes[width] = zp-2.5*log10(float(coef.sum()))
    return dict(status="OK",totalMagnitudes=modes)


def summarize(ids, scores, role, baseline):
    changes = [median(abs(v[role]) for v in scores[i])-median(abs(v[baseline]) for v in scores[i]) for i in ids]
    return dict(pairs=len(changes),medianDeltaMag=median(changes),improved=sum(v<-1e-10 for v in changes),
                worsened=sum(v>1e-10 for v in changes))


def main(runtime, fitter, donor, output):
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import WCS

    raw = {name:json.loads(checked(ROOT/name,digest)) for name,digest in PINS.items()}
    co, controls = raw["coorte-r4.json"],raw["controlli.json"]
    fit_pre, log_pre = raw["preflight-completo.json"],raw["riscontro-quattro-log.json"]
    if fit_pre["completeVisits"]!=4 or fit_pre["geometryCompletePairs"]!=69 or not all(v["logMatched"] for v in log_pre["visits"]):
        raise ValueError("Frozen experiment admission fails")
    incoming = json.loads(checked(donor,DONORS))
    offsets = {w:{r["donor"]:r["externalShift"] for r in incoming["comparisons"] if r["width"]==w}
               for w in (0.9,1.1)}
    axis = np.arange(-4,5)
    helper = ast.parse(checked(fitter,HELPER).decode())
    shift_def = [node for node in helper.body if isinstance(node,ast.FunctionDef) and node.name=="shifted_weights"]
    if len(shift_def)!=1:
        raise ValueError("Pinned interpolation helper differs")
    symbols = dict(np=np,axis=axis)
    exec(compile(ast.Module(body=shift_def,type_ignores=[]),str(fitter),"exec"),symbols)
    entries = {(r["visit"],r["product"]):next(a for a in r["attempts"] if a.get("file"))
               for r in raw["prodotti-completi.json"]["products"]}
    visits = [m["filefracday"] for m in co["selected"]["visits"]]
    star_fits, pair_fits = {}, {}
    for visit in visits:
        for kind in ("sciimg","mskimg","sciimgdaopsfcent"):
            r = entries[(visit,kind)]
            checked(ROOT/r["file"],r["sha256"])
        path = lambda kind: ROOT/entries[(visit,kind)]["file"]
        image,h = fits.getdata(path("sciimg"),header=True)
        mask,mh = fits.getdata(path("mskimg"),header=True)
        psf = fits.getdata(path("sciimgdaopsfcent")).astype(float)
        if not 0<=float(-np.minimum(psf,0).sum())<=.02 or np.unravel_index(psf.argmax(),psf.shape)!=(11,11):
            raise ValueError("Empirical PSF shape not supported")
        psf = np.maximum(psf,0)
        psf/=psf.sum()
        iw,mw = WCS(h).celestial,WCS(mh).celestial
        kernel = {w:psf_at_width(np,psf,w) for w in WIDTHS}
        def put(pos, profiles):
            return measure(np,image,mask,iw,mw,pos,profiles,symbols["shifted_weights"],axis,h["SATURATE"],h["MAGZP"])
        star_fits[visit] = {r["id"]:put([r["position"]],{1:psf}) for r in controls["controls"]}
        pair_fits[visit] = {r["faint"]:put(r["positions"],kernel) for r in co["candidates"]}
    both = lambda table, ids: {i for i in ids if all(table[v][i]["status"]=="OK" for v in visits)}
    stars = both(star_fits,(r["id"] for r in controls["controls"]))
    pairs = both(pair_fits,(r["faint"] for r in co["candidates"]))
    mags = {r["id"]:r["catalogMagnitude"] for r in controls["controls"]}
    by_pair = {r["faint"]:r for r in co["candidates"] if r["faint"] in pairs}
    bands = [[i for i in sorted(pairs) if lo<=by_pair[i]["separation"]<hi
              or hi==6 and by_pair[i]["separation"]==hi] for lo,hi in BANDS]
    coverage = len(pairs)>=12 and min(map(len,bands[1:]))>=3
    if not coverage:
        raise ValueError(f"Pair coverage below frozen threshold: {[len(b) for b in bands]}")
    zeros, scores = {}, {w:{i:[] for i in sorted(pairs)} for w in offsets}
    by_visit = {}
    for visit in visits:
        folds = []
        for fold in controls["folds"]:
            train = stars.intersection(fold["train"])
            held = stars.intersection(fold["held"])
            if len(train)<20 or len(held)<20 or train & held:
                raise ValueError("Control coverage below frozen threshold")
            diffs = {i:mags[i]-star_fits[visit][i]["totalMagnitudes"][1] for i in train|held}
            zero = median(diffs[i] for i in sorted(train))
            folds.append(dict(zero=zero,axis=fold["axis"],side=fold["side"],train=len(train),held=len(held),
                              heldMedianAbsoluteMag=median(abs(diffs[i]-zero) for i in sorted(held))))
        zeros[visit] = folds
        by_visit[visit] = {}
        for w in offsets:
            for i in sorted(pairs):
                p = by_pair[i]
                ref = -2.5*log10(sum(10**(-.4*m) for m in p["magnitudes"]))
                f = pair_fits[visit][i]["totalMagnitudes"]
                record = {}
                for name,width,offset in [("nominal",1,0),("common",w,0),
                                           *((d,w,shift) for d,shift in offsets[w].items())]:
                    record[name] = median(abs(f[width]+c["zero"]+offset-ref) for c in folds)
                scores[w][i].append(record)
            by_visit[visit][w] = {
                role: summarize(sorted(pairs),{i:[scores[w][i][-1]] for i in pairs},role,"nominal")
                for role in offsets[w]
            }
    summary = [dict(bounds=b,arms={w:{d:{ref:summarize(ids,scores[w],d,ref) for ref in ("nominal","common")}
                                      for d in offsets[w]} for w in offsets}) for b,ids in zip(BANDS,bands)]
    misses = {v:dict(pairs=dict(Counter(r["status"] for r in pair_fits[v].values())),
                    controls=dict(Counter(r["status"] for r in star_fits[v].values()))) for v in visits}
    result = dict(schema="BKL046_ZTF_NGC663_FOUR_VISIT_RESULT_V1",pins=PINS,donorSha256=DONORS,
                  completePairs=len(pairs),completeControls=len(stars),strataCounts=[len(b) for b in bands[1:]],
                  coverageFloorMet=coverage, nominalCalibration=zeros,strata=summary, byVisit=by_visit,
                  pairScores=scores,visits=visits,fitCounts=misses,absoluteFluxQualified=False,
                  nativeExecutions=0,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(result,writer,sort_keys=True,indent=2,allow_nan=False)
        writer.write("\n")


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
