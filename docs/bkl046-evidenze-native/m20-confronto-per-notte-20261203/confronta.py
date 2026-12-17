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

    raw_sha="967469e937d20fd8fdd87f7cfcfcbaeffed590119f8136ca008ec091db33c5bd"
    science=json.loads(pin(directory/"punti-per-notte.json",raw_sha))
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

    def setup(name,day):
        sky,x,y=grids[name]
        inputs=science["fields"][name]["nights"][day]["epochs"]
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

    first_ps1_pin="1325e1ce237c3e78193ebdf6a2697ef3516a08f0e83128374ce9218fbb5aacc3"
    late_ps1_pin="100650f6c5834fa3b0abfd72db7a0d619d8923fccb579a215c69e49be91c3ebc"
    third=json.loads(pin(volume/"BKL046-MARS-M20-PanSTARRS-indipendente-20261203"/
                         "riscontro-PS1.json",first_ps1_pin))
    extra=json.loads(pin(volume/"BKL046-MARS-M20-PanSTARRS-replica-notti-20261203"/"candidati"/
                         "riscontro-PS1.json",late_ps1_pin))
    for label,region in extra["fields"].items():
        if set(region)&set(third["fields"][label]):
            raise ValueError("Duplicate Pan-STARRS1 exposure")
        third["fields"][label].update(region)

    watch_sha="3cddd94cf08b7042204d65d5c64cb0fc751db412adec4eafa0749e2ed2c55fee"
    former=json.loads(pin(volume/"BKL046-MARS-M20-RAW-InstCal-SkyMapper-20261203"/"riscontro.json",watch_sha))
    scores={tuple(row["patch"]):row["outer"]["original"]["byMetric"]["raw"]["median"]
            for row in former["cases"] if "original" in row["outer"]}
    extremes=[min(scores,key=scores.get),max(scores,key=scores.get)]
    if extremes!=[(0,1),(1,1)]:
        raise ValueError("Selected peripheral contrast differs")


    def summarize(matrix, columns):
        rows=[]
        instrument=lambda name:name.split("-",1)[0]
        for i,j in itertools.combinations(range(len(columns)),2):
            a,b=columns[i],columns[j]
            group=" / ".join(sorted((instrument(a),instrument(b))))
            c=rho(matrix[:,i],matrix[:,j])
            rows.append(dict(group=group,first=a,second=b,spearman=c))
        keys=sorted({r["group"] for r in rows})
        return dict(pairwise=rows,medianByGroup={k:median(chosen) for k in keys
              if (chosen:=[row["spearman"] for row in rows if row["group"]==k and row["spearman"] is not None])})

    def combine(base,patch,epoch):
        if patch is None:
            label="center"
            region=np.ones(len(base["active"]),dtype=bool)
        else:
            a,b=patch
            label=f"outer{a}{b}"
            region=(base["x"]//21==a)&(base["y"]//21==b)
        row=third["fields"][label][epoch]
        grid=np.asarray(row["valuesOnFrozenGrid"],dtype=float)
        if int(region.sum())!=len(grid):
            raise ValueError("Pan-STARRS1 region does not match the previous TAN grid")
        new=np.full(len(region),np.nan)
        new[region]=grid
        common=base["active"]&np.isfinite(new)
        region_data=dict(x=base["x"],y=base["y"],active=common,matrix=base["matrix"]|{"PS1-"+epoch:new})
        return region_data,tiles(region_data,common)

    def evaluate(data,lookup,xy):
        summary=dict(points=int(data["active"].sum()),individualTiles=len(lookup))
        if len(xy)<8:
            return summary
        cols=list(data["matrix"])
        values=np.asarray([lookup[v] for v in xy])
        summary.update(columns=cols,matchedValues=values.tolist(),raw=summarize(values,cols))
        fitted=plane.holdout([x for x,_ in xy],values,xy)
        if fitted is not None:
            summary.update(detrended=summarize(np.asarray(fitted[0]),cols),foldsTrainTest=fitted[1])
        return summary

    cases=[]
    shared=set.intersection(*(set(d) for d in third["fields"].values()))
    for day in sorted(science["fields"]["center"]["nights"]):
        center,outer=setup("center",day),setup("outer",day)
        for epoch in sorted(shared):
            c,ct=combine(center,None,epoch)
            for patch in extremes:
                o,ot=combine(outer,patch,epoch)
                xy=sorted(set(ct)&set(ot))
                cases.append(dict(decamNight=day,patch=patch,epoch=epoch,
                                  product="stack" if epoch=="stack" else "warp",
                                  matchedSubtiles=xy,center=evaluate(c,ct,xy),outer=evaluate(o,ot,xy)))

    report=dict(schema="BKL046_M20_PS1_SKYMAPPER_DECAM_BY_NIGHT_V1",rawPointsSha256=raw_sha,
                earlyPs1Sha256=first_ps1_pin,latePs1Sha256=late_ps1_pin,selectionBaselineSha256=watch_sha,selectedPatches=extremes,
                cases=cases,scientificClosures=0,pixInsightStarted=False)
    with (directory/"confronto.json").open("x", encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")
    for row in cases:
        print(row["decamNight"],row["epoch"],row["patch"],len(row["matchedSubtiles"]))
        for region in ("center","outer"):
            a=row[region]
            print(region,a["points"],a.get("raw",{}).get("medianByGroup"),
                  a.get("detrended",{}).get("medianByGroup"))


if __name__=="__main__":
    main()

