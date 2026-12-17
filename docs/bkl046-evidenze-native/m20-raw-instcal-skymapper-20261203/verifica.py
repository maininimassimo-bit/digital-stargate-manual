from hashlib import sha256
from io import BytesIO
import importlib.util
import itertools
import json
from pathlib import Path
from statistics import median
import sys
from zipfile import ZipFile


def pin(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest()!=expected:
        raise ValueError(f"Different content at {path}")
    return value


def main():
    directory,runtime,volume,archive=map(Path,sys.argv[1:])
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy.io import fits
    from astropy.io.votable import parse_single_table
    from astropy.time import Time
    from astropy.wcs import WCS

    raw_sha="03610516699fa947941c38c7bd251af0a58365b4c7314c9c92e7db68b27172aa"
    science=json.loads(pin(volume/"BKL046-MARS-M20-DECam-raw-instcal-20261203"/"punti-DECam.json",raw_sha))
    if science["order"]!=["scalarOverscanTimesGain","rowOverscanTimesGain","InstCal"]:
        raise ValueError("Changed M20 RAW columns")
    comparator=volume/"BKL046-MARS-DECam-SkyMapper-scala-comune-v1"/"confronta.py"
    source=pin(comparator,"ad0a1c4fb5c4422b7c371c5418ba1797cdeac7f7263d28cc55fb15bfa5a10718").decode("utf-8").replace("\r\n","\n")
    _,found,sampler=source.partition("\ndef samples(image,mask,sky):")
    if not found or "\ndef rank(values):" not in sampler:
        raise ValueError("SkyMapper sampler not found")
    body=sampler.split("\ndef rank(values):",1)[0]
    space={"WCS":WCS,"np":np}
    exec(compile("def samples(image,mask,sky):"+body,"SkyMapper-pinned-WCS","exec"),space)

    gradient=volume/"BKL046-MARS-DECam-SkyMapper-gradienti-appaiati-20261203"/"verifica.py"
    gradient_sha="3db17eb7b22d8dbbaa292a9e3eda7faf7b9dadcb29d39c3af807a0b453e861fb"
    pin(gradient,gradient_sha)
    spec=importlib.util.spec_from_file_location("verified_plane",gradient)
    plane=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(plane)

    def geometry(name):
        outer=name=="outer"
        size=63 if outer else 21
        x,y=[v.ravel() for v in np.meshgrid(np.arange(size),np.arange(size))]
        w=WCS(naxis=2)
        w.wcs.crval=(270.2856210503295,-23.206966123595173) if outer else (270.53042606668174,-22.98215669016691)
        w.wcs.crpix=[1,1]
        w.wcs.cdelt=[1,1]
        w.wcs.ctype=["RA---TAN","DEC--TAN"]
        sky=w.pixel_to_world((x-size//2)*(.6/257),(y-size//2)*(.6/257)).icrs
        if science["fields"][name]["x"]!=x.tolist() or science["fields"][name]["y"]!=y.tolist():
            raise ValueError("DECam and SkyMapper grids are different")
        return sky,x,y

    def samples(raw,sky,when):
        with fits.open(BytesIO(raw["fits"])) as data, fits.open(BytesIO(raw["mask"])) as quality:
            h=data[0].header
            if (h["FILTER"],h["EXPTIME"],h["MJD-OBS"])!=("r",100,when):
                raise ValueError("Unexpected SkyMapper observation identity")
            return space["samples"](data[0],quality[0],sky),Time(when,format="mjd")

    grids={name:geometry(name) for name in ("center","outer")}
    sdata={name:{} for name in grids}
    center_dir=volume/"BKL046-MARS-DECam-riferimento-r-v1"
    center_meta=json.loads(pin(center_dir/"acquisizione.json",
                               "ad724f0c0be0b026631fdbd410433d47dd59bfc2d857f7fa70c06542f234d81d"))
    for entry in center_meta:
        if entry["Field"]=="M20":
            raw={k:pin(center_dir/entry[k]["file"],entry[k]["sha256"]) for k in ("fits","mask")}
            sdata["center"][entry["ImageId"]]=samples(raw,grids["center"][0],float(entry["Mjd"]))
    outer_archive=pin(archive/"BKL046-MARS-DECam-SkyMapper-campo-v1.zip",
                      "60f802aa14ef992763e2370d565c4b2791cebede7cb60e7e5c5b233c0fc5e775")
    with ZipFile(BytesIO(outer_archive)) as z:
        outer=json.loads(z.read("riscontro-posizioni.json"))["fields"]["M20"]
        if outer["tile"]!=[0,0]:
            raise ValueError("Different peripheral extraction")
        for entry in outer["epochs"]:
            raw={}
            for kind,item in entry["assets"].items():
                values=z.read(item["file"])
                if sha256(values).hexdigest()!=item["sha256"]:
                    raise ValueError("Different archival FITS")
                raw[kind]=values
            sdata["outer"][entry["image"]]=samples(raw,grids["outer"][0],entry["mjd"])

    gaia=pin(archive/"BKL046-MARS-DECam-maschera-Gaia-v1.zip",
             "2d4da4e4ca71984079b01db8cee26f29ee69a037c57d9ea62f1b3415c898f819")
    with ZipFile(BytesIO(gaia)) as z:
        part,=json.loads(z.read("cataloghi.json"))["fields"]["M20"]["parts"]
        raw=z.read(part["name"]+".vot")
        if sha256(raw).hexdigest()!=part["sha256"]:
            raise ValueError("Different frozen Gaia field")
        stars=parse_single_table(BytesIO(raw)).to_table(use_names_over_ids=True)
        helper=z.read("analisi.py").decode("utf-8-sig")
    method,found,_=helper.partition("\ndef main():")
    if not found:
        raise ValueError("Gaia propagation boundary missing")
    ns={"__name__":"archived_gaia","__file__":str(directory/"verifica.py")}
    exec(compile(method,"Gaia-pinned-helper","exec"),ns)

    epochs={name:{k.split("-")[0] for k in rows} for name,rows in sdata.items()}
    paired=epochs["center"]&epochs["outer"]
    if paired!={"20190429153439","20190828100441"}:
        raise ValueError("Unexpected common SkyMapper observations")
    comparison=json.loads(pin(volume/"BKL046-MARS-DECam-SkyMapper-scala-comune-v1"/"riscontro-abbinato.json",
                             "ffedad629aa0834c397d16500d86d6813b422192e85afec3b929c91006d4c300"))
    old_support={tuple(p["patch"]):p["subtiles"] for p in comparison["fields"]["M20"]}

    def setup(name):
        sky,x,y=grids[name]
        inputs=science["fields"][name]["epochs"]
        images={f"raw-{e}":np.asarray(row[1],dtype=float) for e,row in inputs.items()}
        images.update({f"InstCal-{e}":np.asarray(row[2],dtype=float) for e,row in inputs.items()})
        references={f"SkyMapper-{e}":v[0] for e,v in sdata[name].items() if e.split("-")[0] in paired}
        active=np.logical_and.reduce([np.isfinite(v) for v in images.values()] +
                                    [np.isfinite(r[0]) for r in sdata[name].values()])
        ii=np.flatnonzero(active)
        xyz=sky[ii].cartesian.xyz.value.T
        for _,when in sdata[name].values():
            pos,_=ns["stellar_positions"](np,stars,when)
            active[ii] &= ns["min_sep"](np,xyz,pos)>6
        return dict(x=x,y=y,active=active,matrix=references|images)

    def tiles(region, keep):
        x,y=region["x"]%21, region["y"]%21
        result={}
        for a,b in itertools.product(range(4),repeat=2):
            ii=keep&(x//5==a)&(y//5==b)
            if int(ii.sum())>=8:
                result[a,b]=[float(np.median(v[ii])) for v in region["matrix"].values()]
        return result

    def rho(a,b):
        def rank(v):
            _,idx,counts=np.unique(v,return_inverse=True,return_counts=True)
            return (np.cumsum(counts)-(counts+1)/2)[idx]
        if np.ptp(a)==0 or np.ptp(b)==0:
            return None
        return float(np.corrcoef(rank(a),rank(b))[0,1])

    def correlations(rows,names):
        matrix=np.asarray(rows)
        pairs=[]
        for i,k in enumerate(names):
            if k.startswith("SkyMapper-"):
                for j,v in enumerate(names):
                    if v.startswith("InstCal-"):
                        exp=v.split("-")[-1]
                        raw=rho(matrix[:,i],matrix[:,names.index("raw-"+exp)])
                        inst=rho(matrix[:,i],matrix[:,j])
                        pairs.append(dict(skyMapper=k,decam=exp,raw=raw,instCal=inst,
                                          deltaInstCalMinusRaw=inst-raw if raw is not None and inst is not None else None))
        def summarize(key):
            values=[r[key] for r in pairs if r[key] is not None]
            return dict(min=min(values),median=median(values),max=max(values)) if values else None
        return dict(pairs=pairs,byMetric={k:summarize(k) for k in ("raw","instCal","deltaInstCalMinusRaw")})

    def record(data, xy, lookup, support):
        names=list(data["matrix"])
        r=dict(points=int(support.sum()),tiles=len(lookup))
        if len(xy)<8:
            return r
        rows=[lookup[k] for k in xy]
        r.update(order=names,matchedMedianValues=rows,original=correlations(rows,names))
        result=plane.holdout([a for a,_ in xy],rows,xy)
        if result is not None:
            r.update(detrended=correlations(result[0],names),foldsTrainTest=result[1])
        return r

    center,outer=setup("center"),setup("outer")
    center_full=tiles(center,center["active"])
    cases=[]
    for a,b in sorted(old_support):
        selected=outer["active"]&(outer["x"]//21==a)&(outer["y"]//21==b)
        local=tiles(outer,selected)
        coords=sorted(set(local)&set(center_full))
        cases.append(dict(patch=[a,b],historicalSkyMapperInstCalTiles=old_support[a,b],matchedSubtiles=coords,
                          center=record(center,coords,center_full,center["active"]),
                          outer=record(outer,coords,local,selected)))
    report=dict(schema="BKL046_M20_RAW_INSTCAL_SKYMAPPER_MATCHED_V1",rawPointsSha256=raw_sha,
                gradientVerifierSha256=gradient_sha,skyMapperSharedEpochs=sorted(paired),minMatchedSubtiles=8,
                cases=cases, scientificClosures=0,pixInsightStarted=False)
    with (directory/"riscontro.json").open("x", encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")
    for row in cases:
        print(row["patch"],len(row["matchedSubtiles"]),
              [[label,r["points"], {k:{m:round(v["median"],5) for m,v in r[k]["byMetric"].items() if v}
               for k in ("original","detrended") if k in r}] for label,r in
               (("center",row["center"]),("outer",row["outer"]))])


if __name__=="__main__":
    main()

