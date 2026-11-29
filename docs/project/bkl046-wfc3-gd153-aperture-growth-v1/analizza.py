from hashlib import sha256
from itertools import combinations
import json
from math import hypot, log10
from pathlib import Path
from statistics import mean, median
import sys

NAMES = {
    "gd": ("BKL046-WFC3-GD153-incertezza-dither-v1", "riscontro.json", "bbccd93334fa2b7f082ff0b134e3bd2f7fd8c4498fc12517f9bdfc630911b24a"),
    "observations": ("BKL046-WFC3-GD153-correzione-epoca-v1", "osservazioni.json", "5e114979c2ce2a6a248fd89fadae8a8146842e5d8a1e274a920142ec264c092f"),
    "grw": ("BKL046-WFC3-GRW70-aperture-growth-v1", "riscontro.json", "5d42f0e20af4d6b6304d2a8e1cfb514682a1b2b2f7d462e8b87f3c5f97a87323"),
}
MODELS = ("errOnly", "medianMad", "medianSector")
COLORS = ("F438W-F606W", "F438W-F814W", "F606W-F814W")
TOL = 1e-8


def frozen(path, obj):
    data = (json.dumps(obj, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError(f"Replay differs: {path}")
    else:
        with path.open("xb") as output:
            output.write(data)
    return sha256(data).hexdigest()


def inputs(volume):
    data = {}
    for key, (folder, name, expected) in NAMES.items():
        content = (volume / folder / name).read_bytes()
        if sha256(content).hexdigest() != expected:
            raise ValueError(f"Changed input: {key}")
        data[key] = json.loads(content)
    return data


def indexed(rows, key):
    result = {key(row): row for row in rows}
    if len(result) != len(rows):
        raise ValueError("Duplicate source row")
    return result


def main():
    root, volume, target = map(Path, sys.argv[1:])
    protocol = frozen(root / "protocollo.json", dict(schema="BKL046_GD153_UVIS1_APERTURE_GROWTH_V1",
        axis="FILTER_COLOR/2", parents=NAMES, chip=1, radiiPx=[5,10],
        physicalVisitAggregation="Equal-weight mean of 2 dither triplets per visit; independent exposure ERR/sky terms only",
        comparison="Same three colors and radii on UVIS1; report GD153 within-visit dithers separately",
        limitations="Correlated color comparisons; observing setups and detector positions are not matched across stars"))
    source = inputs(volume)
    gd = source["gd"]
    flux = indexed(gd["exposures"], lambda r: r["file"])
    transforms = indexed(source["observations"]["transforms"], lambda r: (r["visit"],r["band"]))
    rows = indexed(gd["rows"], lambda r:(r["visit"],r["color"],r["radiusPx"]))
    visits = sorted({key[0] for key in transforms})
    if (len(visits),len(flux),len(transforms),len(rows)) != (4,12,12,24) or {r["file"] for r in transforms.values()} != flux.keys():
        raise ValueError("Unsupported cohort")
    growth = {}
    physical = {}
    aperture_offset = {}
    for visit in visits:
        for color in COLORS:
            estimates = []
            for band in color.split("-"):
                descriptor = transforms[visit,band]
                if descriptor["chip"] != 1:
                    raise ValueError("GD153 detector differs")
                frame = flux[descriptor["file"]]
                f5,f10 = (frame["flux"][str(radius)] for radius in (5,10))
                if not 0 < f5 < f10:
                    raise ValueError("Unsupported flux")
                corrected = descriptor["apertureCorrectedCountRate"]
                estimates.append((2500*log10(f10/f5),frame["estimates"],
                                  2500*log10(corrected["10"]/corrected["5"])))
            r5,r10 = (rows[visit,color,radius] for radius in (5,10))
            contribution = estimates[0][0] - estimates[1][0]
            errors = {m:hypot(*(terms[m]["growthSigmaMmag"] for _,terms,_ in estimates)) for m in MODELS}
            corrected_contribution = estimates[0][2] - estimates[1][2]
            offset = corrected_contribution - contribution
            if abs(aperture_offset.setdefault(color, offset)-offset) > TOL:
                raise ValueError("Radius correction varies between triplets")
            if (max(abs(errors[m]-r5["growthSigmaMmag"][m]) for m in MODELS) > TOL or
                    abs(corrected_contribution - (r5["officialResidualMmag"]-r10["officialResidualMmag"])) > TOL or
                    r5["physicalVisit"] != r10["physicalVisit"]):
                raise ValueError("Nested aperture identity disagrees")
            growth[visit,color] = dict(effectMmag=contribution,sigmaMmag=errors)
            physical[visit] = r5["physicalVisit"]
    groups = {p:[v for v in visits if physical[v]==p] for p in sorted(set(physical.values()))}
    if sorted(map(len,groups.values())) != [2,2]:
        raise ValueError("Expected two visits, each with two separate dithers")

    def contrast(color, left, right):
        a,b = ([growth[v,color] for v in frames] for frames in (left,right))
        effect = mean(r["effectMmag"] for r in a)-mean(r["effectMmag"] for r in b)
        errors = {m:hypot(*(r["sigmaMmag"][m]/len(a) for r in a),*(r["sigmaMmag"][m]/len(b) for r in b))
                  for m in MODELS}
        return dict(color=color, left=left, right=right, effectMmag=effect, sigmaMmag=errors,
                    absoluteOverSigma={m:abs(effect)/sigma for m,sigma in errors.items()})

    gd_dither = [contrast(color,[a],[b]) for a,b in groups.values() for color in COLORS]
    left,right = groups.values()
    gd_visit = [contrast(color,left,right) for color in COLORS]
    grw = [row for row in source["grw"]["comparisons"] if row["chip"]==1]
    if not grw or {row["color"] for row in grw} != set(COLORS):
        raise ValueError("Incomplete chip-matched comparison")
    by_color = {}
    for gd_row in gd_visit:
        color = gd_row["color"]
        sample = [r for r in grw if r["color"] == color]
        by_color[color] = dict(gd153AbsMmag=abs(gd_row["effectMmag"]),
                               grwAbsMedianMmag=median(abs(r["flcMmag"]) for r in sample),
                               grwAbsMaxMmag=max(abs(r["flcMmag"]) for r in sample))
    summary = dict(gdFrames=len(flux),gdPhysicalVisits=list(groups),grwVisitPairs=len({tuple(r["visits"]) for r in grw}),
                   grwColorComparisons=len(grw),gdDitherMaxMmag=max(abs(r["effectMmag"]) for r in gd_dither),
                   gdVisitMaxMmag=max(abs(r["effectMmag"]) for r in gd_visit),
                   gdVisitAbove3={m:sum(r["absoluteOverSigma"][m]>3 for r in gd_visit) for m in MODELS},
                   gdDitherAbove3={m:sum(r["absoluteOverSigma"][m]>3 for r in gd_dither) for m in MODELS},
                   grwAbove3={m:sum(r["flcOverSigma"][m]>3 for r in grw) for m in MODELS},byColor=by_color)
    digest=frozen(target, dict(protocolSha256=protocol, summary=summary, gdDither=gd_dither,gdVisits=gd_visit, fixedApertureCorrectionMmag=aperture_offset,
                               grwChip1=grw, scientificClosures=0, nativeExecutions=0))
    print(digest,json.dumps(summary,sort_keys=True))


if __name__=="__main__":
    main()

