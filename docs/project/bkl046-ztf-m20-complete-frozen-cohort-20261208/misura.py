"""Measure the independent clean ZTF sample with the pinned local sampler."""
from hashlib import sha256
import json
from pathlib import Path
import sys


def pinned(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"SOURCE_HASH {path.name}")
    return data


def main(root, local, output):
    source = local / "misura.py"
    scope = dict(__name__="local_sampler")
    exec(compile(pinned(source, "57613c6192ce20015ba938f636f3d087ccded1c3a47e49395938692d20589a7e"),
                 str(source), "exec"), scope)
    np,u,SkyCoord = (scope[name] for name in ("np","u","SkyCoord"))
    read_image,sample,require = (scope[name] for name in ("read_image","sample","require"))
    plan_raw = pinned(root / "piano.json", "a7deaa0e750fc32be56b9669380765864e2fcb066abe864efa8a23903985d5cf")
    plan = json.loads(plan_raw)
    config = json.loads(pinned(local/"protocollo.json",
                               "66a91edcb51e1b1e49d643ba62da80d649c5ac41ea2b28c48bd82c693478aad6"))
    parent = json.loads(pinned(local/"riscontro.json",
                               "071a39b1b8e70bb2609d9c1ac7bddfefe64471f9f8afa352c88136429b66615c"))
    require(plan["pins"]["targetIcrsDegrees"] == config["target"], "TARGET")
    pairs = [("lunar",r["dark"],r["bright"]) for r in plan["lunar"]]
    pairs += [("control",r["earlier"],r["later"]) for r in plan["controls"]]
    visits = {v["ref"]:v for pair in pairs for v in pair[1:]}
    nights = {v["night"] for v in visits.values()}
    require(len(nights) == len(visits) == 2*len(pairs) and all(a["night"][:4]==b["night"][:4] for _,a,b in pairs),
            "RESERVED_NIGHTS")
    raw = (root / "acquisizione.json").read_bytes()
    rows = json.loads(raw)
    index = {(r["ref"],r["kind"]):r for r in rows}
    require(len(index) == len(rows) and set(index) == {(ref,kind) for ref in visits
                                                       for kind in ("sciimg","mskimg")}, "PRODUCT_SCOPE")
    recoveries = {}
    for name in ("recupero.json","recupero-2.json","recupero-3.json","recupero-4.json","recupero-5.json","recupero-6.json","recupero-7.json","recupero-8.json"):
        if not (root / name).exists():
            continue
        recovery_raw = (root / name).read_bytes()
        recovery = json.loads(recovery_raw)
        if isinstance(recovery, dict):
            recovery = [recovery]
        require(isinstance(recovery,list), "RECOVERY_FORMAT")
        require(len(recovery) == len({(r["ref"],r["kind"]) for r in recovery}), "RECOVERY_DUPLICATE")
        require({(r["ref"],r["kind"]) for r in recovery} ==
                {key for key, row in index.items() if row.get("unavailable")}, "RECOVERY_SCOPE")
        for item in recovery:
            index[(item["ref"],item["kind"])] = item
        recoveries[name] = sha256(recovery_raw).hexdigest()
    inner,outer = config["radiiArcsec"]
    extent = np.arange(-outer, outer+1, config["gridArcsec"])
    east,north = [a.ravel() for a in np.meshgrid(extent,extent)]
    radius = np.hypot(east,north)
    keep = (radius >= inner) & (radius <= outer)
    target = SkyCoord(*config["target"],unit="deg",frame="icrs")
    sky = SkyCoord(east[keep]*u.arcsec, north[keep]*u.arcsec,
                   frame=target.skyoffset_frame()).transform_to("icrs")
    require(len(sky) == parent["nSky"], "SKY_GRID")

    measured,checks,quality = {},{},{}
    for ref,visit in visits.items():
        items = [index[(ref,kind)] for kind in ("sciimg","mskimg")]
        if any(item.get("unavailable") for item in items):
            continue
        images = []
        for item in items:
            name = f"ztf_{ref}_000282_zr_c11_o_q2_{item['kind']}.fits"
            require(name == item["file"], "PRODUCT_NAME")
            data, header, wcs = read_image(root/name,item["sha256"])
            require(abs(header["OBSJD"] - visit["jd"]) < 1e-6, "VISIT_TIME")
            if item["kind"] == "sciimg":
                require(header["INFOBITS"] == 0, "FITS_QUALITY")
                quality[ref] = {key:header[key] for key in ("INFOBITS","MAGZP","MAGLIM","MOONALT")}
            x,y = wcs.world_to_pixel(target)
            h,w = data.shape
            require(-.5 <= x < w-.5 and -.5 <= y < h-.5, "M20_OUTSIDE")
            images.append((data, header, wcs))
        measured[ref],checks[ref] = sample(*images,sky)

    records = []
    for group,earlier,later in pairs:
        a,b = earlier["ref"],later["ref"]
        missing = [dict(ref=ref,kind=kind) for ref in (a,b) for kind in ("sciimg","mskimg")
                   if index[(ref,kind)].get("unavailable")]
        row = dict(group=group, baseline=a, comparison=b, year=int(a[:4]), missingProducts=missing)
        if not missing:
            first,second = measured[a],measured[b]
            keep = np.isfinite(first) & np.isfinite(second)
            fraction = float(keep.mean())
            row.update(nCommon=int(keep.sum()),commonFraction=fraction)
            if keep.sum() >= config["minimumSamples"] and fraction >= config["minimumCommonFraction"]:
                row["comparisonMinusBaselineDn"] = float(np.median(second[keep]-first[keep]))
        records.append(row)
    summaries = {}
    for group in ("lunar","control"):
        group_records = [r for r in records if r["group"] == group]
        values = [r["comparisonMinusBaselineDn"] for r in group_records if "comparisonMinusBaselineDn" in r]
        summaries[group] = dict(candidates=len(group_records), measured=len(values),
                                positive=sum(value > 0 for value in values),
                                medianDn=float(np.median(values)) if values else None,
                                minDn=min(values) if values else None, maxDn=max(values) if values else None,
                                maxAbsoluteDn=max(map(abs,values)) if values else None)
    by_year = {}
    for year in sorted({r["year"] for r in records}):
        rows = [r for r in records if r["year"] == year]
        by_year[year] = {}
        for group in ("lunar","control"):
            subset = [r for r in rows if r["group"] == group]
            values = [r["comparisonMinusBaselineDn"] for r in subset if "comparisonMinusBaselineDn" in r]
            by_year[year][group] = dict(candidates=len(subset), measured=len(values),
                                        medianDn=float(np.median(values)) if values else None)
    result = dict(schema="BKL046_ZTF_M20_CLEAN_REPLICA_2020_2025_V1",
                  nSky=len(sky), pairs=records, summaries=summaries, byYear=by_year, quality=quality,
                  planSha256=sha256(plan_raw).hexdigest(), productsSha256=sha256(raw).hexdigest(),
                  recoverySha256=recoveries, maxScienceToMaskResidualPixels=checks,
                  nativeExecutions=0, scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        writer.write(json.dumps(result, indent=2, sort_keys=True, allow_nan=False)+"\n")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))