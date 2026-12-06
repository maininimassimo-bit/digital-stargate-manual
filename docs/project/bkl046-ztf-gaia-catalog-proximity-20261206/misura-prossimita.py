"""Stratify frozen pre-SPFC contrast by catalog proximity, without claiming detection."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import runpy
import sys
import warnings

CONTRAST_SCRIPT = "cb863665065a194bb120f19f6bf134d9e814ee31ac30c32519ce76800228abfa"
CONTRAST_RESULTS = "9879ddc82dcbf554aa05d88817d34e1b004258823aa617ea49e398f40b86d7e3"
LIMITS = (14910, 19500)
BIN_NAMES = ("atMost3Px", "above3AtMost7Px", "above7AtMost12Px", "above12Px")


def get(path, pin):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != pin:
        raise ValueError(f"Exact input differs: {path.name}")
    return raw


def nearest(points, catalog, target_indices, offsets, np, chunk=128):
    distances = np.full((len(points), len(offsets)), np.inf)
    for j, (dx, dy) in enumerate(offsets):
        for start in range(0, len(points), chunk):
            end = min(start + chunk, len(points))
            x = points[start:end, 0, None] + dx - catalog[None, :, 0]
            y = points[start:end, 1, None] + dy - catalog[None, :, 1]
            squared = x * x + y * y
            if (dx, dy) == (0, 0):
                squared[np.arange(end - start), target_indices[start:end]] = np.inf
            distances[start:end, j] = np.sqrt(np.min(squared, axis=1))
    return distances


def self_test(np):
    catalog = np.asarray([[0, 0], [3, 0], [12, 0], [20, 0], [20, 0], [41, 0]], dtype=float)
    indices = np.asarray([0, 1, 4, 5])
    offsets = [(0, 0), (20, 0), (-20, 0)]
    whole = nearest(catalog[indices], catalog, indices, offsets, np, chunk=2)
    oracle = np.asarray([[min(np.hypot(*(catalog[i] + offset - query)) for j, query in enumerate(catalog)
                              if offset != (0, 0) or i != j) for offset in offsets] for i in indices])
    assert np.array_equal(whole, oracle)
    assert whole[0, 0] == 3 and whole[2, 0] == 0 and whole[0, 1] == 0
    assert np.digitize([0, 3, 3.1, 7, 7.1, 12, 12.1], [3, 7, 12], right=True).tolist() == [0, 0, 1, 1, 2, 2, 3]


def describe(scores, np):
    n = len(scores)
    if n == 0:
        return {"records": 0, "aboveAllOwnControls": 0, "medianPairedContrast": None}
    paired = scores[:, 0] - np.median(scores[:, 1:], axis=1)
    return {"records": n, "aboveAllOwnControls": int(np.count_nonzero(np.all(scores[:, :1] > scores[:, 1:], axis=1))),
            "medianPairedContrast": float(np.median(paired))}


def field_result(projected, mag, inside, pixels, working, clean, expected, method, np):
    yy, xx = np.mgrid[-12:13, -12:13]
    image = pixels, working, clean, yy, xx
    offsets = method["OFFSETS"]
    computed = {}
    # Positions just outside the image can be neighbours of an in-frame point or control.
    finite = np.isfinite(projected).all(axis=1)
    finite_catalog = projected[finite]
    mapped = np.full(len(projected), -1)
    mapped[np.flatnonzero(finite)] = np.arange(len(finite_catalog))
    for idx in np.flatnonzero(inside):
        x, y = projected[idx]
        scores = [method["measure"](x + dx, y + dy, image, np) for dx, dy in offsets]
        if all(score is not None and score[0] is not None for score in scores):
            computed[idx] = [score[0] for score in scores]
    result = {}
    for limit in LIMITS:
        key = str(limit / 1000)
        selected = np.asarray([idx for idx in computed if mag[idx] <= limit], dtype=np.int64)
        scores = np.asarray([computed[idx] for idx in selected], dtype=float)
        if len(selected) != expected[key]["exactCommonSupport"] or not np.isfinite(scores).all():
            raise ValueError("Frozen contrast denominator differs")
        total = describe(scores, np)
        if total["aboveAllOwnControls"] != expected[key]["aboveEveryOwnControl"] or not np.isclose(
                total["medianPairedContrast"], expected[key]["pairedIndexDifferenceQuantiles10_50_90"][1],
                rtol=0, atol=1e-10):
            raise ValueError("Frozen contrast values differ")
        distance = nearest(projected[selected], finite_catalog, mapped[selected], offsets, np)
        strata = np.digitize(distance[:, 0], [3, 7, 12], right=True)
        has_control_neighbour = np.any(distance[:, 1:] <= 7, axis=1)
        groups = {}
        for i, label in enumerate(BIN_NAMES):
            rows = strata == i
            groups[label] = {"all": describe(scores[rows], np),
                            "controlWithin7Px": describe(scores[rows & has_control_neighbour], np),
                            "noControlWithin7Px": describe(scores[rows & ~has_control_neighbour], np)}
        if sum(row["all"]["records"] for row in groups.values()) != len(selected):
            raise ValueError("Proximity partition differs")
        computed_result = dict(total=total, taggedWithAnyControlNeighbourWithin7Px=int(has_control_neighbour.sum()),
                               sourceNeighbourStrata=groups)
        result[key] = computed_result
    return result


def main(root, frozen_geometry, contrast_folder, output):
    get(contrast_folder / "misura-contrasto.py", CONTRAST_SCRIPT)
    method = runpy.run_path(str(contrast_folder / "misura-contrasto.py"))
    expected = json.loads(get(contrast_folder / "riscontro.json", CONTRAST_RESULTS))["fields"]
    get(frozen_geometry / "misura-impronte.py", method["GEOMETRY_PIN"])
    base = runpy.run_path(str(frozen_geometry / "misura-impronte.py"))
    warnings.filterwarnings("ignore", category=base["FITSFixedWarning"])
    np = base["np"]
    if (base["astropy"].__version__, np.__version__) != ("7.2.0", "2.3.5"):
        raise ValueError("Scientific runtime changed")
    self_test(np)
    decoder_file = frozen_geometry / "lettore-xpsd.py"
    get(decoder_file, base["READER_PIN"])
    decoder = runpy.run_path(str(decoder_file))
    subject = json.loads(get(root / "BKL046-MARS-ZTF-soggetto-supporto-stellare-20261204/soggetto.json", base["SUBJECT_PIN"]))
    inventory = json.loads(get(root / "BKL046-MARS-ZTF-inventario-Gaia-SP-20261204/riscontro.json", base["INVENTORY_PIN"]))
    descriptors = {row["field"]: row for row in subject["workingFits"]}
    frames = {name: base["frame"](root, row) for name, row in descriptors.items()}
    targets = {field: decoder["cone"](image[4]) for field, image in frames.items()}
    rows = {name: [] for name in frames}

    def observe(field, record):
        _, ra, dec, mag, positive, pm_ra, pm_dec, flags = record
        if positive and mag <= 19500:
            rows[field].append((ra, dec, mag, pm_ra, pm_dec, flags))

    counts = Counter()
    catalog = root / "Gaia-DR3-SP-PixInsight-small-1.0.0"
    for item in inventory["verifiedSmallSet"]:
        report, _ = decoder["measure_file"](catalog / item["name"], item, targets, counts, observe)
        print(f"Verified {item['name']}: {report['index']['decodedLeaves']} intersecting leaf blocks", flush=True)
    fields = {}
    for name, image in frames.items():
        wcs, working, clean, epoch, *_ = image
        if len(rows[name]) != counts[name]:
            raise ValueError("Verified cone population differs")
        ra, dec, mag, pm_ra, pm_dec, flags = np.asarray(rows[name], dtype=float).T
        valid = ((flags.astype(np.int64) & 1) == 0) & np.isfinite(pm_ra) & np.isfinite(pm_dec)
        coords = base["to_sky"](ra, dec, np.where(valid, pm_ra, 0), np.where(valid, pm_dec, 0), epoch - 2016)
        x, y, inside = base["locations"](wcs, coords, working.shape)
        row = descriptors[name]["fits"]
        pixels = base["fits"].getdata(base["checked"](root / row["path"], row["sha256"]), memmap=False)
        fields[name] = field_result(np.column_stack((x, y)), mag, inside, pixels, working, clean,
                                    expected[name], method, np)
    result = {"schema": "BKL046_ZTF_GAIA_CATALOG_PROXIMITY_STRATA_V1", "contrastPin": CONTRAST_RESULTS,
              "candidateNeighbours": "Projected positions with positive encoded Gaia SP and quantized G<=19.5 in the padded local cone",
              "targetSelfOmittedAtCenterOnly": True, "controlNeighbourRadiusPx": 7,
              "scientificClosures": 0, "pixInsightStarted": False, "nativeAssociationValidated": False,
              "fields": fields}
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(result, writer, sort_keys=True, indent=2, allow_nan=False)
        writer.write("\n")


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
