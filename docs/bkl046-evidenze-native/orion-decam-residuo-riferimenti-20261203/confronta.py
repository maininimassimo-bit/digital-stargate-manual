from hashlib import sha256
from pathlib import Path
import sys


def main():
    home, runtime, result, earlier, fresh, workspace = map(Path, sys.argv[1:])
    original = earlier / "BKL046-MARS-DECam-SkyMapper-scala-comune-v1" / "confronta.py"
    source = original.read_bytes()
    if sha256(source).hexdigest() != "ad0a1c4fb5c4422b7c371c5418ba1797cdeac7f7263d28cc55fb15bfa5a10718":
        raise ValueError("Archived sampler differs")
    text = source.decode("utf-8").replace("\r\n", "\n")
    prefix = text.split("\ncentral_archive=", 1)[0]
    if prefix == text:
        raise ValueError("Archived loading boundary missing")
    argv = sys.argv
    sys.argv = [str(original), str(home), str(runtime), str(result)]
    namespace = {"__name__": "archived_sampler", "__file__": str(original)}
    try:
        exec(compile(prefix, str(original), "exec"), namespace)
    finally:
        sys.argv = argv
    run(home, result, earlier, fresh, workspace, namespace)


def run(home, result, earlier, fresh, workspace, s):
    from io import BytesIO
    import itertools
    import json
    from statistics import median
    import tempfile
    from zipfile import ZipFile

    np, WCS, fits, Time = (s[k] for k in ("np", "WCS", "fits", "Time"))
    def pinned_bytes(path, digest, size=None):
        return s["verify"](path.read_bytes(), digest, size)

    archived_sample = s["samples"]
    upstream, support = s["upstream"], s["support"]
    masker = s["masking"]
    assets = json.loads(pinned_bytes(fresh / "acquisizione.json",
        "06bec58908abdfe9acc3f0aa44b35fc192cfc3c80f38b65603da7a2aa41bd7a8"))
    query = json.loads(pinned_bytes(fresh / "riscontro.json", assets["queryReportSha256"]))
    centre_rows = json.loads(pinned_bytes(
        earlier / "BKL046-MARS-DECam-riferimento-r-v1" / "acquisizione.json",
        "ad724f0c0be0b026631fdbd410433d47dd59bfc2d857f7fa70c06542f234d81d"))
    baseline = json.loads(pinned_bytes(
        earlier / "BKL046-MARS-DECam-SkyMapper-scala-comune-v1" / "riscontro.json",
        "5b28b3f0efe0321d006ca11a2171ddc0aa246ee0d0b4eccf7e8e6f5b3ba32af4"))
    central_baseline = json.loads(pinned_bytes(
        earlier / "BKL046-MARS-DECam-SkyMapper-confronto-v1" / "diagnostica.json",
        "c39ad9cf7d854c439bceab8dcefae954894fe04ccd1a179f87fafbae4c28ac56"))
    pinned_rows = central_baseline["fields"]["Orion"]
    new_assets = {(r["label"], r["image"], r["kind"]): r for r in assets["assets"]}
    step = 0.6/257

    def grid(anchor, size):
        w = WCS(naxis=2)
        w.wcs.crval = anchor
        w.wcs.crpix = [1, 1]
        w.wcs.cdelt = [1, 1]
        w.wcs.ctype = ["RA---TAN", "DEC--TAN"]
        a, b = np.meshgrid(np.arange(size), np.arange(size))
        sky = w.pixel_to_world((a.ravel()-size//2)*step, (b.ravel()-size//2)*step).icrs
        return sky, a.ravel(), b.ravel()

    def sample_pair(raws, sky, seconds, mjd):
        with fits.open(BytesIO(raws["fits"])) as data, fits.open(BytesIO(raws["mask"])) as quality:
            image, mask = data[0], quality[0]
            hdr = image.header
            if (hdr["FILTER"], hdr["EXPTIME"], hdr["MJD-OBS"]) != ("r", seconds, mjd):
                raise ValueError("FITS header does not match SIAP")
            values = archived_sample(image, mask, sky)
            metrics = {"fourCleanNeighbours": int(np.isfinite(values).sum()),
                       "shape": list(image.shape), "mjd": mjd, "exposureSeconds": seconds}
        return values, Time(mjd, format="mjd"), metrics

    def sample_new(label, epoch, sky):
        row, = [r for q in query["queries"] if q["label"] == label for r in q["rows"]
                if r["unique_image_id"].split("-")[0] == epoch]
        name = row["unique_image_id"]
        available = {kind: new_assets[label, name, kind] for kind in ("fits", "mask")}
        raws = {kind: pinned_bytes(fresh / r["file"], r["sha256"], r["bytes"])
                for kind, r in available.items()}
        return name, sample_pair(raws, sky, row["exptime"], row["mjd_obs"])

    center_sky, cx, cy = grid((83.94765024759708, -5.192042308305871), 21)
    outer_sky, ox, oy = grid((83.72164378886836, -5.416999259161917), 63)
    center_sm, outer_sm = {}, {}
    for entry in centre_rows:
        if entry["Field"] == "Orion":
            directory = earlier / "BKL046-MARS-DECam-riferimento-r-v1"
            raws = {k: pinned_bytes(directory / entry[k]["file"], entry[k]["sha256"], entry[k]["bytes"])
                    for k in ("fits", "mask")}
            center_sm[entry["ImageId"]] = sample_pair(raws, center_sky, 100, float(entry["Mjd"]))
    outer = s["pinned"](home / "BKL046-MARS-DECam-SkyMapper-campo-v1.zip",
                        "60f802aa14ef992763e2370d565c4b2791cebede7cb60e7e5c5b233c0fc5e775")
    with ZipFile(outer) as archive:
        manifest = json.loads(archive.read("riscontro-posizioni.json"))["fields"]["Orion"]
        for entry in manifest["epochs"]:
            raws = {k: s["verify"](archive.read(r["file"]), r["sha256"], r["bytes"])
                    for k, r in entry["assets"].items()}
            outer_sm[entry["image"]] = sample_pair(raws, outer_sky, 100, entry["mjd"])

    def decam(sky, scope):
        ctx = scope["ctx"]
        frozen = s["namespace"]["frozen_samples"]
        interp = s["sample_periphery"]
        pairs = [
            frozen(scope["first"], ctx["first_files"], "Orion", sky, scope, upstream),
            frozen(scope["second"], ctx["second_files"], "Orion", sky, scope, upstream),
            interp("Orion-3", sky, scope, upstream, support),
            interp("Orion-4", sky, scope, upstream, support),
        ]
        return {str(meta["EXPNUM"]): (values, Time(meta["DATE-OBS"]), {})
                for values, meta in pairs}

    with tempfile.TemporaryDirectory(dir=workspace) as temp:
        scope, _, _ = upstream.prior_sources(Path(temp))
        center_dec = decam(center_sky, scope)
        outer_dec = decam(outer_sky, scope)
    if list(center_dec) != pinned_rows["exposureOrder"][-4:] or list(center_dec) != list(outer_dec):
        raise ValueError("Unexpected frozen DECam exposure order")
    with ZipFile(s["pinned"](home / "BKL046-MARS-DECam-maschera-Gaia-v1.zip",
                            "2d4da4e4ca71984079b01db8cee26f29ee69a037c57d9ea62f1b3415c898f819")) as catalogue:
        cat_index = json.loads(catalogue.read("cataloghi.json"))
        part, = cat_index["fields"]["Orion"]["parts"]
        stars = s["verify"](catalogue.read(part["name"] + ".vot"), part["sha256"])
    table = s["parse_single_table"](BytesIO(stars)).to_table(use_names_over_ids=True)

    def select(sky, data):
        values = [r[0] for r in data.values()]
        keep = np.logical_and.reduce([np.isfinite(v) for v in values])
        ids = np.flatnonzero(keep)
        vectors = sky[ids].cartesian.xyz.value.T
        for _, when, _ in data.values():
            positions, _ = masker.stellar_positions(np, table, when)
            keep[ids] &= masker.min_sep(np, vectors, positions) > 6
        return int(len(ids)), keep

    def tiles(matrix, keep, x, y):
        rows = {}
        for a, b in itertools.product(range(4), repeat=2):
            ii = keep & (x//5 == a) & (y//5 == b)
            if int(ii.sum()) >= 8:
                rows[a,b] = [float(np.median(v[0][ii])) for v in matrix.values()]
        return rows

    def verify_baseline(rebuilt, archived):
        if set(rebuilt) != set(archived):
            raise ValueError("Reconstructed support differs")
        for key in rebuilt:
            np.testing.assert_allclose(rebuilt[key], archived[key], rtol=2e-8, atol=1e-8)

    baseline_c = center_sm | center_dec
    baseline_o = outer_sm | outer_dec
    geom_c, eligible_c = select(center_sky, baseline_c)
    geom_o, eligible_o = select(outer_sky, baseline_o)
    verify_baseline(tiles(baseline_c, eligible_c, cx, cy),
                    {tuple(r["tile"]): r["medianByExposure"] for r in pinned_rows["tiles"]})
    archived_patches = {tuple(p["patch"]): p for p in baseline["fields"]["Orion"]["patches"]}
    for (x,y), patch in archived_patches.items():
        local = eligible_o & ((ox//21)==x) & ((oy//21)==y)
        verify_baseline(tiles(baseline_o, local, ox%21, oy%21),
                        {tuple(r["tile"]): r["medianByExposure"] for r in patch["subtiles"]})

    import importlib.util
    from collections import defaultdict

    ps1_pin = "d07583358579266243eaf96f5dd9e67e5bbc9bd3f1ed66f9fe9f6b6f997fee5f"
    ps1 = json.loads(pinned_bytes(
        earlier/"BKL046-MARS-Orion-PanSTARRS-indipendente-20261203"/"riscontro-PS1.json",ps1_pin))
    comparison_pin = "0f49845acc5fd217469c00db120879324ae63f24c2e809d46593a12794d5d26d"
    earlier_results = json.loads(pinned_bytes(
        earlier/"BKL046-MARS-Orion-riscontro-WCS-epoche-SkyMapper-20261203"/"riscontro.json",comparison_pin))
    deep, = [r for r in earlier_results["cases"] if r["case"]=="main_100s"]
    gradient = earlier/"BKL046-MARS-DECam-SkyMapper-gradienti-appaiati-20261203"/"verifica.py"
    gradient_pin = "3db17eb7b22d8dbbaa292a9e3eda7faf7b9dadcb29d39c3af807a0b453e861fb"
    pinned_bytes(gradient, gradient_pin)
    spec = importlib.util.spec_from_file_location("verified_plane", gradient)
    plane = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(plane)

    x,y = 2,0
    region=(ox//21==x)&(oy//21==y)
    sky_patch=outer_sky[region]
    name,obs=sample_new("outer-20","20161127150000",sky_patch)
    outer_sources={k:(v[0][region], v[1], v[2]) for k,v in baseline_o.items()} | {name:obs}
    center_sources=baseline_c
    gc,kc=select(center_sky,center_sources)
    go,ko=select(sky_patch,outer_sources)
    groups={"center":(center_sources,kc,cx,cy), "outer20":(outer_sources,ko,ox[region]%21,oy[region]%21)}
    for region_name, (matrix,keep,tx,ty) in groups.items():
        key="center" if region_name=="center" else "outer"
        if int(keep.sum())!=deep[key]["afterGaia"] or list(matrix)!=deep[key]["exposures"]:
            raise ValueError(f"Three-way baseline did not reproduce in {region_name}")
        rebuild=tiles(matrix,keep,tx,ty)
        for k,r in zip(deep["matchedSubtiles"],deep[key+"Medians"],strict=True):
            np.testing.assert_allclose(rebuild[tuple(k)],r,rtol=2e-8,atol=1e-8)

    decam_pin="dbd8dcc230469abe08990f2e9b39d69c7e38b5f59424dcf177c08e6e884c6bad"
    decam=json.loads(pinned_bytes(Path(__file__).parent/"punti-DECam.json",decam_pin))
    added_pin="683091800d06d2a7f4247d93882dbd76dfd8fef5a58c8af350c96ed857e459d9"
    expanded=json.loads(pinned_bytes(
        earlier/"BKL046-MARS-Orion-PanSTARRS-epoche-aggiuntive-20261203"/"candidati"/"riscontro-PS1.json",added_pin))
    for label, datasets in expanded["fields"].items():
        if set(datasets)&set(ps1["fields"][label]):
            raise ValueError("Duplicate Pan-STARRS observation")
        ps1["fields"][label].update(datasets)

    versions={"raw":0,"scaledInstCal":2,"removed":3}

    def aggregate(products):
        registry={}
        for label,(base,eligible,x,y) in groups.items():
            raw=decam["fields"][label]
            if raw["x"]!=x.tolist() or raw["y"]!=y.tolist():
                raise ValueError("Different numerical grid")
            if sorted(raw["epochs"])!=sorted(center_dec):
                raise ValueError("Different archived exposures")
            keep=eligible.copy()
            images={}
            references={}
            external_names=[k for k in base if "-" in k and not k.startswith("20160911182235")]
            for k in external_names:
                references["SkyMapper-"+k]=base[k][0]
            for k in products:
                references["PS1-"+k]=np.array(ps1["fields"][label][k]["valuesOnFrozenGrid"],dtype=float)
            for exp, array in raw["epochs"].items():
                vectors=np.array(array,dtype=float)
                both=np.isfinite(vectors[1])&np.isfinite(base[exp][0])
                np.testing.assert_allclose(vectors[1,both],base[exp][0][both],rtol=5e-9,atol=2e-8)
                for key,idx in versions.items():
                    images[f"{key}-{exp}"]=vectors[idx]
            matrix=references|images
            for row in matrix.values():
                keep &= np.isfinite(row)
            found={}
            for a,b in itertools.product(range(4),repeat=2):
                use=keep&(x//5==a)&(y//5==b)
                if int(use.sum())>=8:
                    found[a,b]=[float(np.median(v[use])) for v in matrix.values()]
            registry[label]=dict(rows=found,names=list(matrix),counts=int(keep.sum()))
        return registry

    def stats(xy,matrix,names):
        ranks=[s["rank"](v) for v in matrix.T]
        pairs=[]
        groups_by_instrument=defaultdict(list)
        for i,k in enumerate(names):
            if k.split("-",1)[0] not in ("SkyMapper","PS1"):
                continue
            for j,label in enumerate(names):
                family=label.split("-",1)[0]
                if family not in versions:
                    continue
                a,b=ranks[i],ranks[j]
                either_constant=(np.ptp(a)==0 or np.ptp(b)==0)
                rho=None if either_constant else float(np.corrcoef(a,b)[0,1])
                pairs.append(dict(external=k,variant=label,spearman=rho))
                if rho is not None:
                    groups_by_instrument[k.split("-",1)[0],family].append(rho)
        medians={}
        for (camera,version),group in groups_by_instrument.items():
            medians.setdefault(camera,{})[version]=median(group)
        design=np.column_stack((np.ones(len(xy)),np.asarray(xy)-np.asarray(xy).mean(axis=0)))
        fit,_,rank,_=np.linalg.lstsq(design,matrix,rcond=None)
        if rank!=3:
            raise ValueError("Degenerate orientation")
        angle={k:float(np.degrees(np.arctan2(dx,dy))%360)
               for k,dx,dy in zip(names,*fit[1:],strict=True)}
        return dict(medianCorrelation=medians,pairs=pairs,skyPositionAnglesDeg=angle)

    products=[["55910.41125"],["56331.30044"],["56636.38997"],["55910.41125","56636.38997"]]
    result_rows=[]
    for group in products:
        candidates=aggregate(group)
        xy=sorted(set.intersection(*(set(d["rows"]) for d in candidates.values())))
        row=dict(products=group,matchedSubtiles=xy,regions={})
        for label,data in candidates.items():
            obj=dict(points=data["counts"],nIndividualTiles=len(data["rows"]))
            row["regions"][label]=obj
            if len(xy)<8:
                continue
            names=data["names"]
            matrix=np.asarray([data["rows"][k] for k in xy])
            obj.update(exposureColumns=names,matchedMedianValues=matrix.tolist(),original=stats(xy,matrix,names))
            fitted=plane.holdout([a for a,_ in xy],matrix,xy)
            if fitted is not None:
                obj["detrended"]=stats(xy,np.asarray(fitted[0]),names)
                obj["foldsTrainTest"]=fitted[1]
        result_rows.append(row)

    report=dict(schema="BKL046_ORION_REMOVED_SIGNAL_EXTERNAL_COHORT_V1",pointExportSha256=decam_pin,
                previousBaselineSha256=comparison_pin,ps1SamplesSha256=ps1_pin,extraPS1SamplesSha256=added_pin,
                planarHoldoutSha256=gradient_pin,minJointSubtiles=8,cases=result_rows,
                scientificClosures=0,pixInsightStarted=False)
    with result.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")
    for row in result_rows:
        print(row["products"],len(row["matchedSubtiles"]))
        for key,d in row["regions"].items():
            print(key,d["points"],d.get("original",{}).get("medianCorrelation"),
                  d.get("detrended",{}).get("medianCorrelation"))


if __name__=="__main__":
    main()

