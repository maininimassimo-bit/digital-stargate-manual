"""Intersect the frozen M20 sample grid with ESO per-detector footprints."""
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import re
import sys


HERE = Path(__file__).resolve().parent
COVERAGE = "BKL046-ZTF-M20-Riferimenti-r-Inventario-20261207/copertura.py"
PINS = {
    COVERAGE: "4a7f164a0f614ac9ff94d1f59df9f7e9df3d9b2bd3f764975b86ff1ebe1ae8cd",
    "result.csv": "d8f1705ecd62d26562411bde071cc80d08b85c89e31c4b67b926fdd76b3da09b",
}
HOOK = "        old_distance={label:float(center.separation(SkyCoord(*value,unit=u.deg)).deg)"


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def pinned(base, name):
    data = (base / name).read_bytes()
    need(sha256(data).hexdigest() == PINS[name], "SOURCE:" + name)
    return data.decode("utf-8-sig")


def parse_region(value):
    prefix = "UNION J2000 ("
    need(value.startswith(prefix) and value.endswith(")"), "REGION_FRAME")
    polygons = value[len(prefix):-1].strip().split("POLYGON J2000 ")
    need(not polygons[0] and len(polygons) == 33, "32_CCD_FOOTPRINT")
    points = [list(map(float, piece.split())) for piece in polygons[1:]]
    need(all(len(piece) == 8 for piece in points), "CCD_POLYGONS")
    return points


def main(root, work):
    entries = list(csv.DictReader(StringIO(pinned(HERE, "result.csv"))))
    need(len(entries) == 45 and len({row["dp_id"] for row in entries}) == 45, "TAP_RESULT")
    source = pinned(root, COVERAGE)
    need(source.count(HOOK) == 1, "GRID_HOOK")
    result = {}

    def analyze(np, tools, base, xs, ys, sky, clean):
        from astropy.coordinates import FK5
        from astropy.time import Time
        local = sky.transform_to(FK5(equinox=Time("J2000")))
        ra, dec = local.ra.deg, local.dec.deg

        def footprint(rows):
            inside = np.zeros(ra.shape, dtype=bool)
            detectors = []
            for index, row in enumerate(rows):
                vertices = np.asarray(row).reshape(4, 2)
                edges = np.roll(vertices, -1, axis=0) - vertices
                cross = (edges[:, 0, None, None] * (dec - vertices[:, 1, None, None])
                         - edges[:, 1, None, None] * (ra - vertices[:, 0, None, None]))
                positive = (cross >= 0).all(axis=0)
                negative = (cross <= 0).all(axis=0)
                mask = positive | negative
                inside |= mask
                if mask.any():
                    detectors.append(dict(polygonIndex=index, samples=int(mask.sum())))
            return inside, detectors

        by_id = {}
        for row in entries:
            covered, detectors = footprint(parse_region(row["s_region"]))
            by_id[row["dp_id"]] = (row, covered, detectors)
        need(sum(bool(x[2]) for x in by_id.values()) > 0, "NO_DETECTOR_INTERSECTION")

        def aperture_counts(mask):
            out = {}
            eligible = mask.sum(axis=1) >= 20
            for key, case in base["cases"].items():
                width = int(key.split("/")[-1].removesuffix("px"))
                selected = tools["filament"](xs, ys, case["centerXY"], width) >= np.exp(-2.)
                out[key] = dict(cells=int(selected.sum()), coveredAtLeast20of25=int((selected & eligible).sum()),
                                coveredAndCleanAtLeast20of25=int((selected & ((mask & clean).sum(axis=1) >= 20)).sum()))
            return out

        filters = sorted({row["filter"] for row in entries})
        unions = {}
        for band in filters:
            masks = [mask for row, mask, _ in by_id.values() if row["filter"] == band]
            unions[band] = np.logical_or.reduce(masks)
        pairs, masks_by_pair = [], []
        for ha, a, ac in by_id.values():
            if ha["filter"] != "NB_659" or not ac:
                continue
            for red, b, bc in by_id.values():
                if red["filter"] != "r_SDSS" or not bc:
                    continue
                gap = abs(float(ha["t_min"]) - float(red["t_min"])) * 1440
                shared = a & b
                if gap > 115 or not shared.any():
                    continue
                paired = dict(ha=ha["dp_id"], r=red["dp_id"], gapMinutes=gap,
                              commonSamples=int(shared.sum()), cellsAtLeast20of25=int((shared.sum(axis=1) >= 20).sum()),
                              haDetectorCount=len(ac), rDetectorCount=len(bc))
                pairs.append(paired)
                masks_by_pair.append(shared)
        need(pairs, "NO_CLOSE_IN_TIME_PAIR")
        best = max(range(len(pairs)), key=lambda k: (pairs[k]["cellsAtLeast20of25"],
                                                     pairs[k]["commonSamples"], -pairs[k]["gapMinutes"]))
        result.update(
            frozenZtfCells=len(xs), samplesPerCell=25,
            productCountsByFilter={band: sum(row["filter"] == band for row in entries) for band in filters},
            perFilterApertures={band: aperture_counts(mask) for band, mask in unions.items()},
            perProduct=[dict(dpId=oid, filter=row["filter"], mjd=float(row["t_min"]), detectors=detectors,
                             samples=int(covered.sum()), cellsAtLeast20of25=int((covered.sum(axis=1) >= 20).sum()))
                        for oid, (row, covered, detectors) in by_id.items()],
            sameNightPairs=pairs, bestPair=pairs[best], bestPairApertures=aperture_counts(masks_by_pair[best]),
            closePairUnionApertures=aperture_counts(np.logical_or.reduce(masks_by_pair)),
            haRedIUnionApertures=aperture_counts(unions["NB_659"] & unions["r_SDSS"] & unions["i_SDSS"]),
        )

    scope = dict(__name__="m20_vphas_coverage", analyze=analyze)
    source = source.replace(HOOK, "        analyze(np,tools,base,xs,ys,sky,clean)\n" + HOOK)
    exec(compile(source, str(root / COVERAGE), "exec"), scope)
    scope["main"](root, work)
    need(result["frozenZtfCells"] == 1576, "GRID_REPLAY")
    return dict(schema="BKL046_M20_VPHAS_CCD_FOOTPRINT_V1", pins=PINS, result=result,
                geometricCoverageOnly=True, esoFitsRead=False, calibratedContinuumQualified=False,
                scientificClosures=0, nativeExecutions=0)


if __name__ == "__main__":
    result = main(Path(sys.argv[1]), Path(sys.argv[2]))
    with Path(sys.argv[3]).open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")
