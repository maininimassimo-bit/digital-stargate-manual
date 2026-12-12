from hashlib import sha256
import json
from pathlib import Path
import sys


def pinned(path,expected):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=expected:
        raise ValueError(f"Different source {path.name}")
    return data


def main():
    directory,runtime,support,archive=map(Path,sys.argv[1:])
    sys.path.append(str(support))
    fixed=archive/"BKL046-30Dor-coppie-hst-fisse-20261203"
    loader=fixed/"verifica.py"
    source=pinned(loader,"2a7048aa13e4a92d270b527920304da70667afb36826dec924aa57af88fc097d").decode()
    front,found,_=source.partition("\nrows=[]")
    if not found:
        raise ValueError("Missing frozen HST loader boundary")
    scope={"__file__":str(loader)}
    args=sys.argv
    try:
        proto=archive/"BKL046-30Dor-aperture-diffuse-HST-DeMCELS-20261203"
        muse=archive/"BKL046-30Dor-MUSE-cubo-ESO-20261203"
        hst=archive/"BKL046-F656N-30Dor-visite-riservate-v708"
        decam=archive/"BKL046-30Dor-DeMCELS-candidato-fondo-20261203"
        gaia=archive/"BKL046-F656N-verifica-visite-30Dor-v702"/"gaia-mast-response.json"
        sys.argv=[str(loader),str(runtime),str(proto),str(muse),str(hst),str(decam),str(gaia),str(directory/"unused.json")]
        exec(compile(front,str(loader),"exec"),scope)
    finally:
        sys.argv=args
    np,rad,clear,smooth=(scope[k] for k in ("np","rad","clear","smooth"))
    base=scope["s"]["scope0"]
    resolution=scope["s"]["scope"]
    i=next(i for i,row in enumerate(base["patches"]) if row["musePixel"]==[160,288])
    sky=resolution["sky"][i]
    tiles=tuple(scope["tiles"])
    continuum=archive/"BKL046-30Dor-DeMCELS-continuuum-20261203"
    assets=json.loads(pinned(continuum/"ingressi.json","12c3dc64597fdc6fde23bea332d0d42268f0b60b2e8324bb3598587024c05ef4"))["assets"]
    raw={}
    for asset in assets:
        file=continuum/asset["name"]
        if file.stat().st_size!=asset["bytes"]:
            raise ValueError("Unexpected DeMCELS file size")
        pinned(file,asset["sha256"])
        with base["fits"].open(file,memmap=True) as hdus:
            if not hdus[0].header["FILTER"].startswith(asset["product"]):
                raise ValueError("Unexpected DeMCELS passband")
            raw[asset["tile"],asset["product"]]=base["sample"](base["WCS"](hdus[0].header).celestial,hdus[0].data,None,1)[i].reshape(rad.shape)
    audit=json.loads(pinned(fixed/"riscontro.json","f6d1fa07f719f41ce66f99f8f4254b358f0b6459a3816d1ab6ab2e3a816e4f7f"))
    training=archive/"BKL046-30Dor-DeMCELS-scala-continuo-20261203"
    model_bytes=pinned(training/"riscontro.json","5fe4dee66f99cf5046ee4b4d3334a9624725c483f46b7ff331ac984c7a0b1b52")
    scales={tile:np.asarray([row["rSlope"] for row in json.loads(model_bytes)["rows"] if row["tile"]==tile and row["model"]=="r+offset"])
            for tile in tiles}
    if any(len(v)!=176 for v in scales.values()):
        raise ValueError("Different frozen coefficient cohort")
    output=[]
    for row in audit["rows"]:
        if row["pixel"]!=[160,288] or row["width"]!=0 or row["state"]!="EVALUATED":
            continue
        a,b=row["exposures"]
        source_maps={**scope["flux"],**scope["tiles"]}
        data={name:smooth(source_maps[name][i].reshape(rad.shape),clear[i]&np.isfinite(source_maps[name][i].reshape(rad.shape)),0)
              for name in (a,b,*tiles)}
        ap,off=rad<=row["radius"],(rad>=6)&(rad<=8)
        mask=np.logical_and.reduce([np.isfinite(v) for v in data.values()])
        def measure(m):
            return [float((t&m).sum()/t.sum()) for t in (ap,off)]
        if measure(mask)!=row["support"]:
            raise ValueError("Earlier target support differs")
        common=mask&np.logical_and.reduce([np.isfinite(v) for v in raw.values()])
        fractions=measure(common)
        entry=dict(exposures=[a,b],radius=row["radius"],support=fractions,passes=min(fractions)>=.5)
        if entry["passes"]:
            on,ring=ap&common,off&common
            def score(v):
                return float(np.mean(v[on])-np.median(v[ring]))
            case={}
            for tile in tiles:
                published=score(data[tile])
                if fractions==row["support"] and not np.isclose(published,row["contrast"][tile],rtol=0.,atol=1e-10):
                    raise ValueError("Earlier published tile result differs")
                pred=np.asarray([score(raw[tile,"N662"]-s*raw[tile,"r"]) for s in scales[tile]])
                absolute=np.abs(pred-published)
                case[tile]=dict(published=published,n662=score(raw[tile,"N662"]),r=score(raw[tile,"r"]),
                                signAgreements=int(np.sum(np.sign(pred)==np.sign(published))),predictions=len(pred),
                                predictionMinMedianMax=np.quantile(pred,[0,.5,1]).tolist(),
                                absErrorMedianP90=np.quantile(absolute,[.5,.9]).tolist())
            entry["products"]=case
        output.append(entry)
    result=dict(schema="BKL046_30DOR_DEMCELS_CONTINUUM_TRANSFER_V1",trainingPixel=[224,288],targetPixel=[160,288],
                trainingSha256=sha256(model_bytes).hexdigest(),targetHadNoPartInCoefficientEstimation=True,
                frozenCoefficientCountByTile={tile:len(values) for tile,values in scales.items()},
                targetUsesWFC3DeMCELSCommonMasks=True,psfMatchingPerformed=False,nativeExecutions=0,rows=output)
    with (directory/"riscontro.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")
    for radius in (3,5):
        cases=[r for r in output if r["radius"]==radius and r["passes"]]
        for tile in tiles:
            products=[r["products"][tile] for r in cases]
            print(radius,tile,len(cases),sum(r["signAgreements"] for r in products),sum(r["predictions"] for r in products),
                  [min(r["published"] for r in products),max(r["published"] for r in products)],
                  [min(r["predictionMinMedianMax"][0] for r in products),max(r["predictionMinMedianMax"][2] for r in products)],
                  float(np.median([r["absErrorMedianP90"][0] for r in products])))


if __name__=="__main__":
    main()
