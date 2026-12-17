"""Empirical same-visit exposure differences on the frozen N11B drizzle grid."""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys
from tempfile import TemporaryDirectory

parent, plan_path, runtime, engine, archive, output = map(Path,sys.argv[1:])
PLAN = "33a3d2d886ce06b746b378bf1e09dd6fff8fcef1f1fb480601a5beb8bb52b5c7"
SCALES = (.05, .025)
PIXFRACS = (.7, 1.)
ANNULUS = (.55, .70)
MIN_PAIRS = 40
LAGS = (.05, .10)


def read(path, digest):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


plan=json.loads(read(plan_path, PLAN))
driver=parent/"verifica.py"
source=read(driver,plan["baselineDriverSha256"]).decode("ascii")
needle="                        products=[coadd(frames,scale,pixfrac,alignment,phase) for frames in selected.values()]"
if source.count(needle)!=1:
    raise ValueError("Frozen instrumentation point differs")
hook=(
    '\n                        if alignment=="gaia" and phase==0.:\n'
    '                            audit(np, source_id, band, selected, scale, pixfrac, output_x, output_y, coadd)'
)
rows=[]


def audit(np, source_id, band, selected, scale, pixfrac, xx, yy, coadd):
    radius=np.hypot(xx,yy)*scale
    ring=(radius>=ANNULUS[0])&(radius<=ANNULUS[1])
    design=np.stack([np.ones_like(xx),xx,yy],axis=-1)
    for visit, frames in selected.items():
        first,second=(coadd([frame],scale,pixfrac,"gaia",0.) for frame in frames)
        a,b=(first[0].astype(np.float64),second[0].astype(np.float64))
        common=ring&(first[2]==1)&(second[2]==1)&np.isfinite(a)&np.isfinite(b)
        pair=[frame["meta"]["name"] for frame in frames]
        result=dict(source=source_id,filter=band,visit=visit,pair=pair,scaleArcsec=scale,
                    pixfrac=pixfrac,commonPixels=int(common.sum()),ringPixels=int(ring.sum()),lags={})
        if common.sum()<MIN_PAIRS:
            rows.append(dict(result,status="INCOMPLETE_RING"))
            continue
        fit=np.linalg.lstsq(design[common],(a-b)[common],rcond=None)[0]
        residual=(a-b)-design@fit
        rev=np.linalg.lstsq(design[common],(b-a)[common],rcond=None)[0]
        np.testing.assert_array_equal(residual[common],-((b-a)-design@rev)[common])
        vals=residual[common]
        result["differenceMadSigma"]=float(1.4826*np.median(np.abs(vals-np.median(vals))))
        for lag in LAGS:
            stride=round(lag/scale)
            x=(np.s_[:,:-stride],np.s_[:,stride:])
            y=(np.s_[:-stride,:],np.s_[stride:,:])
            result["lags"][str(lag)]={}
            for axis,(left,right) in (("x",x),("y",y)):
                mask=common[left]&common[right]
                left_values=residual[left][mask]
                right_values=residual[right][mask]
                count=int(mask.sum())
                coef=None
                if count>=MIN_PAIRS and min(np.std(left_values),np.std(right_values))>0:
                    coef=float(np.corrcoef(left_values,right_values)[0,1])
                result["lags"][str(lag)][axis]=dict(pairs=count,pearson=coef)
        rows.append(dict(result,status="MEASURED"))


scope={"__name__":"frozen_drizzle_difference","audit":audit}
exec(compile(source.replace(needle,needle+hook),str(driver),"exec"),scope)
args=sys.argv
try:
    for source_id,pin in plan["baselineReceipts"].items():
        name=f"riscontro-{source_id}.json"
        expected=read(parent/name,pin)
        with TemporaryDirectory(dir=output.parent) as temp:
            sys.argv=[str(driver),temp,str(runtime),str(engine),str(archive),source_id]
            scope["main"]()
            if (Path(temp)/name).read_bytes()!=expected:
                raise ValueError("Baseline failed exact replay")
finally:
    sys.argv=args

if len(rows)!=48:
    raise ValueError(f"Expected 48 paired configurations, received {len(rows)}")
pair_ids={tuple(sorted(row["pair"])) for row in rows}
if len(pair_ids)!=4:
    raise ValueError("Expected 4 unique pairs of exposures")
cells=defaultdict(list)
for row in rows:
    for lag, axes in row["lags"].items():
        for axis, measure in axes.items():
            value=measure["pearson"]
            if value is not None:
                key=f"{row['scaleArcsec']}/{row['pixfrac']}/{lag}/{axis}"
                cells[key].append(value)
summary={key:dict(n=len(values),median=median(values),range=[min(values),max(values)])
         for key,values in cells.items()}
report=dict(schema="BKL046_N11B_DRIZZLE_REAL_EXPOSURE_DIFFERENCE_V1",
            planSha256=PLAN,baselineReportsReproduced=3,annulusArcsec=ANNULUS,
            minimumNeighborPairs=MIN_PAIRS,lagArcsec=LAGS,uniquePairs=sorted(pair_ids),
            rows=rows,summary=summary,modelsDetectorNoiseAlone=False,nativeExecutions=0,
            scientificClosures=0)
with output.open("x",encoding="utf-8",newline="\n") as out:
    json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
    out.write("\n")