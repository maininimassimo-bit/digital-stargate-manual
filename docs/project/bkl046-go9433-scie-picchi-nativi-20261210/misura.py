"""Find peaks directly in the short FITS near the projected full-chip trails."""
from hashlib import sha256
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
PLAN = "7fb275e75459a82c461142dfce96153aad9ecaf4f8ce31fdfd15eaf7047243cb"
PARENT = ROOT.parent / "BKL046-GO9433-Scie-Astometria-20261210"
SCIENCE = "8e2616974cf4b4e7520708293a5379b03c8f1bf296928ba3433416b86ee584ea"
REPORT = "acf918cbe030491238ddfe3e78cfdb7df6caeddd5bc9bcfab3b55f306b36b3ce"
COUNTS = "723ac490fa92bfc36460ed4e8d32980a38ad4c67b2c4c962465ea1bf759a5aa9"


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Fixed input differs: {path.name}")
    return raw


def search(api, a, dq, ae, area, w1, w2, offset, points, catalog, count):
    np = api["np"]
    projection = w1.all_world2pix(w2.all_pix2world(points - offset, 0), 0, quiet=True, maxiter=30, tolerance=1e-5)
    if projection.shape != points.shape or not np.isfinite(projection).all():
        raise ValueError("Nonfinite projection of the long trail")
    lower = np.maximum(1, np.floor(projection.min(axis=0)).astype(int) - 3)
    upper = np.minimum(np.asarray(a.shape[::-1]) - 2, np.ceil(projection.max(axis=0)).astype(int) + 3)
    if np.any(upper < lower) or int(np.prod(upper - lower + 1)) > 20000:
        raise ValueError("Unexpected search rectangle in the short exposure")
    candidates = []
    for y in range(lower[1], upper[1] + 1):
        for x in range(lower[0], upper[0] + 1):
            nearest = float(np.sqrt(np.min((projection[:, 0] - x)**2 + (projection[:, 1] - y)**2)))
            if nearest > 3:
                continue
            stamp = a[y-1:y+2, x-1:x+2].reshape(-1)
            center = float(stamp[4])
            if not np.isfinite(stamp).all() or not (center > np.delete(stamp, 4)).all():
                continue
            errors = float(ae[y, x])
            if not np.isfinite(errors) or errors <= 0:
                candidates.append({"position": [x, y], "status": "invalid-peak-error", "dq": int(dq[y, x])})
                continue
            cut = api["stamp"](a, (x, y))
            flag = api["stamp"](dq, (x, y))
            sky = api["sky"](cut, flag) if cut is not None and flag is not None else None
            if sky is None:
                candidates.append({"position": [x, y], "status": "short-background-refused", "dq": int(dq[y, x])})
                continue
            height = center - sky
            if height < max(35, 5*errors):
                continue
            distance = float(np.sqrt(np.min((catalog[:, 0] - x)**2 + (catalog[:, 1] - y)**2)))
            flux = prior["aperture"](api, a, dq, ae, area, (x,y))
            ratio = count["allRecordedElectrons"] / (34*flux["electrons"]) if flux["status"] == "measured" else None
            candidates.append({"position": [x, y], "status": "peak", "dq": int(dq[y,x]),
                               "distanceToProjectedTrail": nearest, "catalogueDistancePixels": distance,
                               "inMatchedCatalogueAt1p5Px": distance <= 1.5, "peakAboveSkyElectrons": height,
                               "shortAperture": flux, "componentToScaledShortAperture": ratio})
    return candidates


if __name__ == "__main__":
    archive, dependencies, output = map(Path, sys.argv[1:])
    checked(ROOT / "PROTOCOLLO.md", PLAN)
    counts_file = ROOT.parent / "BKL046-GO9433-Scie-Fondo-Bilaterale-20261210/riscontro.json"
    counts = {(row["visit"], row["ordinal"]): next(c for c in row["countDiagnostic"] if c["flankGap"] == 10)
              for row in json.loads(checked(counts_file, COUNTS))["observations"]}
    source = PARENT / "misura.py"
    code = checked(source, SCIENCE).decode()
    anchor = 'result.append({"visit": label, "ordinal": ordinal, "sameChipCandidates": near})'
    if code.count(anchor) != 1:
        raise ValueError("Frozen search boundary differs")
    revised = code.replace(anchor, '''result.append({"visit": label, "ordinal": ordinal, "sameChipCandidates": near,
                           "shortPeaks": search(api,a,adq,ae,api["pams"][chip],w1,w2,offset,points,src,counts[label,ordinal])})''')
    prior = {"__name__": "pinned_proximity", "__file__": str(source), "search": search, "counts": counts}
    exec(compile(revised, str(source), "exec"), prior)
    base = json.loads(checked(PARENT / "riscontro.json", REPORT))
    geometry = json.loads(checked(archive / "BKL046-GO9433-scie-chip-intero-20261203/riscontro.json", prior["GEOMETRY"]))
    ref = ROOT.parent / "BKL046-GO9433-Scie-Riferimento-Breve-20261210/riscontro.json"
    refs = {(row["visit"], row["ordinal"]): row for row in json.loads(checked(ref, prior["REFERENCE"]))["rows"]}
    source = archive / "bkl046-ngc104-go9433-aperture-v762/flux-aperture.py"
    code = checked(source, prior["PROGRAM"]).decode().split("\none,reg1=visit(", 1)[0]
    sys.argv = [str(source), str(archive / "bkl046-ngc104-go9433-fits-v756"),
                str(archive / "bkl046-ngc104-go9433-short-matches-v757/short-matches.json"),
                str(output), str(dependencies), str(archive / "bkl046-ngc104-go9433-pam-v759")]
    api = {"__name__": "pinned_short_registration", "__file__": str(source)}
    exec(compile(code, str(source), "exec"), api)
    rows = [row for pair in prior["PAIRS"] for row in prior["compare"](api, geometry["observations"], refs, *pair)]
    if [{k:v for k,v in row.items() if k != "shortPeaks"} for row in rows] != base["rows"]:
        raise ValueError("Frozen proximity analysis did not reproduce")
    report = {"schema": "BKL046_GO9433_EXTENDED_TRAIL_SHORT_IMAGE_PEAKS_V1", "protocolSha256": PLAN,
              "previousProximitySha256": REPORT, "rows": rows, "sourcePhysicallyIdentified": False,
              "scientificClosures": 0, "nativeExecutions": 0}
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(report, writer, sort_keys=True, indent=2, allow_nan=False)
        writer.write("\n")
