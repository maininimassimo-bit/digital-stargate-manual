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

    def summarise(positions, table_rows, names, epochs):
        matrix = np.array([table_rows[k] for k in positions])
        indices = [i for i,n in enumerate(names) if n.split("-")[0] in epochs]
        dids = [i for i,n in enumerate(names) if n in center_dec]
        if len(positions) < 8:
            return dict(reason="FEWER_THAN_8_MATCHED_SUBTILES")
        ranks = [s["rank"](v) for v in matrix.T]
        result = {}
        if any(np.ptp(ranks[i])==0 for i in indices+dids):
            return dict(reason="CONSTANT_RANKS")
        for i in indices:
            scores = {names[j]: float(np.corrcoef(ranks[i], ranks[j])[0,1]) for j in dids}
            result[names[i]] = dict(perDECam=scores, median=median(scores.values()))
        return dict(crossInstrument=result)

    short_epoch = "20191105170223"
    deep_epoch = "20161127150000"
    cr_name, cr_obs = sample_new("center", short_epoch, center_sky)
    result_rows = []
    for case, epoch, patches in (
        ("short_5s", short_epoch, ((1,0),(1,2),(2,0))),
        ("main_100s", deep_epoch, ((2,0),)),
    ):
        for x,y in patches:
            region = ((ox//21)==x)&((oy//21)==y)
            local_sky = outer_sky[region]
            name, obs = sample_new(f"outer-{x}{y}", epoch, local_sky)
            c = baseline_c | ({cr_name: cr_obs} if epoch == short_epoch else {})
            o = {k:(v[0][region], v[1], v[2]) for k,v in baseline_o.items()} | {name:obs}
            gc, kc = select(center_sky, c)
            go, ko = select(local_sky, o)
            tc, to = tiles(c, kc, cx, cy), tiles(o, ko, ox[region]%21, oy[region]%21)
            matching = sorted(set(tc)&set(to))
            epochs = {"20151231124802", epoch}
            result_rows.append(dict(case=case, patch=[x,y], newAssetSkyMapperOuter=obs[2],
                center=dict(jointBeforeGaia=gc, afterGaia=int(kc.sum()), subtileCount=len(tc), exposures=list(c)),
                outer=dict(jointBeforeGaia=go, afterGaia=int(ko.sum()), subtileCount=len(to), exposures=list(o)),
                matchedSubtiles=matching, centerMedians=[tc[k] for k in matching], outerMedians=[to[k] for k in matching],
                centerCross=summarise(matching, tc, list(c), epochs), outerCross=summarise(matching, to, list(o), epochs)))
    report=dict(schema="BKL046_ORION_NEW_EPOCHS_MASKED_SUPPORT_V1",
                archiveAssetManifestSha256=sha256((fresh/"acquisizione.json").read_bytes()).hexdigest(),
                baselinesReproduced=dict(centerTiles=len(pinned_rows["tiles"]), outerPatches=len(archived_patches),
                                         centerBeforeGaia=geom_c, outerBeforeGaia=geom_o),
                cases=result_rows, pixInsightStarted=False, scientificClosures=0)
    with result.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write("\n")
    print(json.dumps({f'{r["case"]}-{r["patch"]}': [r["center"]["afterGaia"],r["outer"]["afterGaia"],len(r["matchedSubtiles"]),
                     r["centerCross"],r["outerCross"]] for r in result_rows}))


if __name__ == "__main__":
    main()

