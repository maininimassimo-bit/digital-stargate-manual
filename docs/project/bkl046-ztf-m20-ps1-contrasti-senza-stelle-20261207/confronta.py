"""Check stellar contamination on matched Pan-STARRS1/ZTF diffuse rank comparisons."""
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import runpy
import sys


SOURCE="BKL046-ZTF-M20-PS1-Contrasti-Appaiati-20261207"
CATALOG="BKL046-ZTF-M20-Censimento-Regione-Ampia-20261207/ps1.csv"
PINS={
    "driver":"6eb236692ef9a14a1fcce4790efa6cb87b1e703de15b4c44538772306e4f8752",
    "report":"6cc4f489868c8ed49371f63c01ff438e5f17e34e889f71dc86e4161c77226fb2",
    "catalog":"f1c3587bc33f4c4614dde2f6bafeae09d9a9f1177eaed95d178c49966af645c8",
    "scales":"59fb95288386371cad68f71a4d7beca619b1e3a7ccd5f6e1db892a4d4357cc5a",
}
SITE='        usable=matched.sum(axis=1)>=20'
CALL='        classify(np,tools,visits,env,paths,base,xs,ys,sky,matched,ps1_values,inputs)\n'


def need(value,reason):
    if not value:
        raise ValueError(reason)


def pinned(path,key):
    raw=path.read_bytes()
    need(sha256(raw).hexdigest()==PINS[key],"SOURCE_PIN:"+key)
    return raw


def main(root,work):
    model=root/SOURCE
    script=model/"confronta.py"
    source=pinned(script,"driver").decode("utf-8-sig")
    previous=json.loads(pinned(model/"riscontro.json","report"))
    need(source.count(SITE)==1,"STELLAR_CONTROL_SITE")
    catalogue=list(csv.DictReader(StringIO(pinned(root/CATALOG,"catalog").decode("utf-8-sig"))))
    stars=[(float(row["raMean"]),float(row["decMean"])) for row in catalogue
           if row["rMeanPSFMag"] and 0<float(row["rMeanPSFMag"])<18 and int(row["nr"])>=2]
    need(len(catalogue)==84058 and len(stars)>100,"CATALOG_ROSTER")
    scale_path=root/"BKL046-ZTF-Fondo-Contrasti-Osservati-20261207/contrasti.py"
    pinned(scale_path,"scales")
    results={}

    def classify(np,tools,visits,env,paths,base,xs,ys,sky,matched,ps1_values,inputs):
        from astropy.coordinates import SkyCoord
        objects=SkyCoord(*np.asarray(stars).T,unit="deg")
        observed=sky.cartesian.xyz.value
        catalogs=objects.cartesian.xyz.value
        flattened=observed.reshape(3,-1).T
        cosine=np.concatenate([np.max(part@catalogs,axis=1)
                               for part in np.array_split(flattened,80)])
        nearest=np.rad2deg(np.arccos(np.clip(cosine,-1.,1.))).reshape(matched.shape)*3600
        # The PS1 selection cone includes every tested sky location plus a 16 arcsec margin.
        center=SkyCoord(269.87,-24.78,unit="deg")
        need(float(sky.separation(center).max().deg)+16/3600<.36,"CATALOG_EDGE")
        night_ids=[row[0] for row in visits]
        _,factor=runpy.run_path(str(scale_path))[
            "scales"](paths[0],"M20",tools["acquisition"],night_ids,tools["fits"],np)
        corr=namespace["correlation"]
        input_planes=[ps1_values]+inputs
        full=matched.sum(axis=1)>=20
        need(int(full.sum())==previous["data"]["commonCells"],"BASELINE_SUPPORT")
        for radius in (4,8,16):
            selected=matched & (nearest>radius)
            shared=selected.sum(axis=1)>=20
            need(np.all(~shared|full),"COMMON_SUPPORT")
            if shared.sum()<100:
                results[str(radius)]=dict(sharedCells=int(shared.sum()),status="INSUFFICIENT_FIELD_SUPPORT")
                continue
            x,y=xs[shared],ys[shared]
            basis=tools["plane_basis"](x,y)
            quadrant=(x>=np.median(x)).astype(int)+2*(y>=np.median(y)).astype(int)
            paired={}
            for name,accepted in (("baselineSameCells",matched),("starExcluded",selected)):
                median_values=np.array([[np.median(row[good]) for row,good in zip(
                    plane[shared],accepted[shared],strict=True)] for plane in input_planes])
                median_values[1:]*=factor[:,None]
                fields=np.vstack((median_values[0],np.median(median_values[1:],axis=0)))
                held=np.zeros_like(fields)
                for group in range(4):
                    training=quadrant!=group
                    need(np.linalg.matrix_rank(basis[training])==3,"SPATIAL_TRAINING_RANK")
                    weights=np.linalg.lstsq(basis[training],fields[:,training].T,rcond=None)[0]
                    held[:,~training]=fields[:,~training]-(basis[~training]@weights).T
                paired[name]=(fields,held)
            cases={}
            for key,case in base["cases"].items():
                width=int(key.split("/")[-1].removesuffix("px"))
                kept=tools["filament"](x,y,case["centerXY"],width)>=np.exp(-2.)
                histories={}
                for name,(plain,held) in paired.items():
                    histories[name]=dict(raw=corr(np,*plain[:,kept]),heldQuadrant=corr(np,*held[:,kept]),
                        omittedScores=[corr(np,*held[:,kept&(quadrant!=group)]) for group in range(4)])
                cases[key]=dict(cells=int(kept.sum()),scores=histories)
            results[str(radius)]=dict(sharedCells=int(shared.sum()),status="MEASURED",keptPositions=int(selected[shared].sum()),
                                      cases=cases)
    namespace={"__name__":"m20_star_rejection","classify":classify}
    exec(compile(source.replace(SITE,CALL+SITE),str(script),"exec"),namespace)
    replay=namespace["main"](root,work)
    need(replay==previous and len(results)==3,"RANK_REPLAY")
    return dict(schema="BKL046_M20_OPTICAL_R_BRIGHT_STAR_SENSITIVITY_V1",pins=PINS,
                catalogueSources=len(stars),catalogueLimitRmag=18,matchedCellsForEveryComparison=True,
                apertureFitsHeldOut=True,thresholdArcsec=[4,8,16],controls=results,
                absoluteDiffuseFluxQualified=False,nativeExecutions=0,scientificClosures=0)


if __name__=="__main__":
    report=main(Path(sys.argv[1]),Path(sys.argv[2]))
    with Path(sys.argv[3]).open("xb") as stream:
        stream.write((json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode())
    for radius,trial in report["controls"].items():
        print(radius,trial["sharedCells"],trial["status"],[(key,row["cells"],row["scores"]["baselineSameCells"]["heldQuadrant"],
            row["scores"]["starExcluded"]["heldQuadrant"]) for key,row in trial.get("cases",{}).items()])
