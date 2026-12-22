"""Measure the reserved dark–dark controls using the pinned local sampler."""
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
    plan_raw = pinned(root / "piano.json", "956467fbbe1a1ac94c7bb020037b52c66c4c3d1e3a5883a2903df2651570329f")
    plan = json.loads(plan_raw)
    config = json.loads(pinned(local/"protocollo.json",
                               "66a91edcb51e1b1e49d643ba62da80d649c5ac41ea2b28c48bd82c693478aad6"))
    parent = json.loads(pinned(local/"riscontro.json",
                               "071a39b1b8e70bb2609d9c1ac7bddfefe64471f9f8afa352c88136429b66615c"))
    require(plan["targetIcrsDegrees"] == config["target"], "TARGET")
    pairs = [(r["earlier"],r["later"]) for r in plan["pairs"]]
    visits = {v["ref"]:v for pair in pairs for v in pair}
    nights = {v["night"] for v in visits.values()}
    require(len(nights) == len(visits) == 2*len(pairs) and not nights.intersection(plan["excludedNights"]),
            "RESERVED_NIGHTS")
    raw = (root / "acquisizione.json").read_bytes()
    rows = json.loads(raw)
    index = {(r["ref"],r["kind"]):r for r in rows}
    require(len(index) == len(rows) and set(index) == {(ref,kind) for ref in visits
                                                       for kind in ("sciimg","mskimg")}, "PRODUCT_SCOPE")
    recoveries = {}
    for name in ("recupero.json", "recupero-2.json"):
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

    measured,checks = {},{}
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
            x,y = wcs.world_to_pixel(target)
            h,w = data.shape
            require(-.5 <= x < w-.5 and -.5 <= y < h-.5, "M20_OUTSIDE")
            images.append((data, header, wcs))
        measured[ref],checks[ref] = sample(*images,sky)

    records = []
    for earlier,later in pairs:
        a,b = earlier["ref"],later["ref"]
        missing = [dict(ref=ref,kind=kind) for ref in (a,b) for kind in ("sciimg","mskimg")
                   if index[(ref,kind)].get("unavailable")]
        row = dict(earlier=a,later=b, missingProducts=missing)
        if not missing:
            first,second = measured[a],measured[b]
            keep = np.isfinite(first) & np.isfinite(second)
            fraction = float(keep.mean())
            row.update(nCommon=int(keep.sum()),commonFraction=fraction)
            if keep.sum() >= config["minimumSamples"] and fraction >= config["minimumCommonFraction"]:
                row["laterMinusEarlierDn"] = float(np.median(second[keep]-first[keep]))
        records.append(row)
    control = [r["laterMinusEarlierDn"] for r in records if "laterMinusEarlierDn" in r]
    lunar = [r["differenceDn"] for r in parent["pairs"] if r["status"]=="MEASURED"]
    result = dict(schema="BKL046_ZTF_M20_HELD_DARK_PAIRS_V1", candidates=len(pairs),
                  measuredPairs=len(control), nSky=len(sky), pairs=records,
                  originalLunarDifferencesDn=lunar,
                  maximumAbsoluteControlDn=max(map(abs,control)) if control else None,
                  planSha256=sha256(plan_raw).hexdigest(), productsSha256=sha256(raw).hexdigest(), recoverySha256=recoveries,
                  maxScienceToMaskResidualPixels=checks, nativeExecutions=0, scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        writer.write(json.dumps(result, indent=2, sort_keys=True, allow_nan=False)+"\n")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))