"""Compare the archived M51 color routes with position-disjoint fit and test stars."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import runpy
import sys

sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
from astropy import units as u
from astropy.io.votable import parse
import numpy as np

base=Path("O:/")
root=Path(__file__).parent
PINS={
    "protocol":"0fd38fa8d91735d9e5604b7a67295f49321e8176a34cba380f2f766b774649e7",
    "method":"53c6257b91206e787a18f02c767c14d31470dc40d252e7c6a00500824b209dec",
    "colorReport":"21b425374b071bb126738ceb2bf9401820431274e1660c59c1c3ce64c15aa9f1",
    "astrometry":"492e0ec0b6d9005c42a49f1ad1d13901c8a43e8d93d9319cc70f9c6b9d834c27",
    "originalSubcohorts":"a7f6cf854bd974f6eda3f37efbb3908897f1fdae394b52cab12273452aaeca08",
}


def pinned(path,name):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=PINS[name]:
        raise ValueError(f"{name} pin differs")
    return raw


protocol=json.loads(pinned(root/"protocollo.json","protocol"))
folder=base/"BKL046-M51-colore-GaiaXP-20261203"
prior=json.loads(pinned(folder/"riscontro.json","colorReport"))
method=folder/"verifica.py"
pinned(method,"method")
old=runpy.run_path(str(method))
sources=old["read_pinned"](base)
direct,bilinear=[json.loads(sources[key]) for key in ("direct","bilinear")]
frames={"direct":[frame["stars"] for frame in direct["frames"]],"bilinear":bilinear["frames"]}
assert bilinear["directRawMeasurementReplayedExactly"]
stars=prior["fitIds"]+prior["testIds"]
assert len(stars)==len(set(stars))==58
qualified=set.intersection(*(set(frame) for group in frames.values() for frame in group))
assert {key for key in qualified if all(frame[key]["status"]=="MEASURED"
        for group in frames.values() for frame in group)}==set(stars)
previous=json.loads(pinned(base/"BKL046-CFA-fase-Gaia-XP-v1"/"gaia.json","originalSubcohorts"))
assert not set(stars)&{row["sourceId"] for field in ("IC1805","M8M20") for row in previous[field]["rows"]}
fitting=np.arange(len(stars))<len(prior["fitIds"])
colors={method:np.asarray([[frame[key]["blueMinusRedMag"] for key in stars] for frame in group])
        for method,group in frames.items()}
table=parse(BytesIO(sources["xp"]),verify="exception").get_first_table().to_table()
assert table["flux"].unit==u.W/(u.m**2*u.nm)
sampled={str(row["source_id"]):row["flux"] for row in table}
raw=np.asarray([sampled[key] for key in stars],dtype=float)
assert raw.shape==(58,41) and np.isfinite(raw).all()
wave=np.arange(400,801,10)
astro=parse(BytesIO(pinned(base/"BKL046-M51-Gaia-riferimento-v1"/"gavo.vot","astrometry"))).get_first_table().to_table()
assert len(set(map(str,astro["source_id"])))==len(astro)
points={str(row["source_id"]):(float(row["ra"]),float(row["dec"])) for row in astro}
ra,dec=np.deg2rad(np.asarray([points[key] for key in stars])).T
r0,d0=np.median(ra),np.median(dec)
den=np.sin(d0)*np.sin(dec)+np.cos(d0)*np.cos(dec)*np.cos(ra-r0)
x=np.cos(dec)*np.sin(ra-r0)/den
y=(np.cos(d0)*np.sin(dec)-np.sin(d0)*np.cos(dec)*np.cos(ra-r0))/den
assert np.isfinite(np.stack([x,y])).all() and (den>0).all()
# Great-circle distances, in arcseconds, for the spatial guard.
delta_r=ra[:,None]-ra[None,:]
delta_d=dec[:,None]-dec[None,:]
distance=np.rad2deg(2*np.arcsin(np.sqrt(np.clip(np.sin(delta_d/2)**2+
    np.cos(dec[:,None])*np.cos(dec[None,:])*np.sin(delta_r/2)**2,0,1))))*3600
families={"east-west":{"east":x>=0,"west":x<0},
          "north-south":{"north":y>=0,"south":y<0},
          "quadrants":{name:a&b for name,a,b in (("NE",x>=0,y>=0),("NW",x<0,y>=0),
                                               ("SE",x>=0,y<0),("SW",x<0,y<0))}}


def read_color(shift):
    integrals=[]
    for low,high in old["WINDOWS"]:
        use=(wave>=low+shift)&(wave<=high+shift)
        integrals.append(np.trapezoid(raw[:,use]*wave[use],wave[use],axis=1))
    assert np.all(np.asarray(integrals)>0)
    return -2.5*np.log10(integrals[0]/integrals[1])


def quantile(residuals):
    return np.quantile(abs(residuals),.9,axis=1)


def evaluate(ref,train,test,kind):
    selection=train|test
    assert not np.any(train&test)
    out={}
    for method,values in colors.items():
        coefficients,error=old["evaluate"](np,ref[selection],values[:,selection],train[selection],kind)
        out[method]=dict(coefficients=coefficients,residuals=error)
    return out


report={}
for shift in protocol["passbandShiftsNm"]:
    ref=read_color(shift)
    shots={}
    for kind in protocol["modelKinds"]:
        comparison=evaluate(ref,fitting,~fitting,kind)
        for route,row in comparison.items():
            previous_route=prior["comparisonsByShiftNm"][str(shift)][kind]["methods"][route]
            np.testing.assert_array_equal(quantile(row["residuals"]),previous_route["heldOutP90Mag"])
        by_guard={}
        for guard in protocol["trainGuardArcsec"]:
            by_family={}
            for family,regions in families.items():
                folds={}
                collected={route:[] for route in colors}
                for name,holdout in regions.items():
                    train=~holdout & (distance[:,holdout].min(axis=1)>=guard)
                    item=dict(fit=int(train.sum()),tested=int(holdout.sum()),guardExcluded=int((~(train|holdout)).sum()))
                    if item["fit"]<protocol["minimumFit"] or item["tested"]<protocol["minimumHeldout"]:
                        folds[name]=dict(item,state="INSUFFICIENT")
                        continue
                    assert distance[np.ix_(train,holdout)].min()>=guard
                    support=(ref[holdout]<ref[train].min())|(ref[holdout]>ref[train].max())
                    actual=evaluate(ref,train,holdout,kind)
                    first,second=(quantile(actual[route]["residuals"]) for route in ("direct","bilinear"))
                    folds[name]=dict(item,state="MEASURED",outsideFitColorSupport=int(support.sum()),
                        minimumFitTestSeparationArcsec=float(distance[np.ix_(train,holdout)].min()),
                        p90DirectMag=first.tolist(),p90BilinearMag=second.tolist(),
                        bilinearMinusDirectP90Mag=(second-first).tolist())
                    for route in colors:
                        collected[route].append(actual[route]["residuals"])
                combined=None
                if all(value["state"]=="MEASURED" for value in folds.values()):
                    assert sum(row["tested"] for row in folds.values())==len(stars)
                    first,second=(quantile(np.concatenate(collected[route],axis=1)) for route in ("direct","bilinear"))
                    combined=(second-first).tolist()
                by_family[family]=dict(folds=folds,uniqueStarOutOfRegionP90DeltaMag=combined)
            by_guard[str(guard)]=by_family
        shots[kind]=by_guard
    report[str(shift)]=shots

total=dict(schema="BKL046_M51_XP_SPATIAL_COLOR_RESULT_V1",pins=PINS,
    stars=len(stars),originalHashSplitReplayedExactly=True,sourceIdsDisjointFromPriorFields=True,
    measuredOpticalResponse=False,firstFrameOnlyFit=True,comparisonByShiftNm=report,
    nativeExecutions=0,scientificClosures=0)
with Path(sys.argv[1]).open("x", encoding="utf-8",newline="\n") as writer:
    json.dump(total,writer,sort_keys=True,indent=2,allow_nan=False)
    writer.write("\n")
