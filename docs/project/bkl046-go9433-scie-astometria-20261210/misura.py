"""Compare existing matched sources to the four full-chip saturated components."""
from hashlib import sha256
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
PLAN = "f3220755804bb05724d2f54119425f8f2ac97c7fc170ddf59f63bb7e1ebf550d"
GEOMETRY = "82d6e768aa31e64882042ca4f15b758289e4f14ff6362ac6e17de0621c5b334d"
REFERENCE = "7eaa5bb6e43c083deaa3a2640d6a424bd5cf611c5f4c3a27779028aa62e05685"
PROGRAM = "823b4d65f2495b30b55ada5a48bc2f5e86de023abc869ac6be0f6a5d9e5e5783"
PAIRS = (("visit01", "j6mf01b0q", "j6mf01b1q", "first", "sourceExtension"),
         ("visit95", "j6mf95l3q", "j6mf95l4q", "second", "targetExtension"))


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Fixed input differs: {path.name}")
    return raw


def component(flags, cx, cy):
    h, w = flags.shape
    points = {(cy + dy, cx + dx) for dy in range(-3, 4) for dx in range(-3, 4)
              if dx * dx + dy * dy <= 9 and flags[cy + dy, cx + dx] & 256}
    todo = list(points)
    while todo:
        dy, dx = todo.pop()
        for y, x in ((dy - 1, dx), (dy + 1, dx), (dy, dx - 1), (dy, dx + 1)):
            if 0 <= y < h and 0 <= x < w and (y, x) not in points and flags[y, x] & 256:
                points.add((y, x))
                todo.append((y, x))
    return [(x, y) for y, x in sorted(points)]


def aperture(api, image, flags, error, weight, coord):
    np = api["np"]
    a, dq, ae, pam = [api["stamp"](plane, coord) for plane in (image, flags, error, weight)]
    if any(value is None for value in (a, dq, ae, pam)):
        return {"status": "short-stamp-edge"}
    region = api["disk"]
    if np.any(dq[region]) or not np.isfinite(a[region]).all():
        return {"status": "short-aperture-dq-or-nonfinite"}
    sky = api["sky"](a, dq)
    if sky is None:
        return {"status": "short-background-refused"}
    value = float(np.sum((a[region].astype(np.float64) - sky) * pam[region], dtype=np.float64))
    if value <= 0:
        return {"status": "nonpositive-short-flux"}
    peaks = api["local_neighbours"](a, dq, ae, region, sky)
    return {"status": "measured", "electrons": value,
            "peaksAtOrAboveFivePercent": sum(peak["relativeCoreFlux"] >= .05 for peak in peaks)}


def compare(api, geometry, reference, label, short, long, coord, chip_key):
    np = api["np"]
    pairs = api["pairs"]["sources"]
    ids = {id(row): index for index, row in enumerate(api["sources"])}
    before, after = api["read"](short, 10), api["read"](long, 340)
    result = []
    for version, (a, adq, w1, chip, ae) in before.items():
        b, bdq, w2, long_chip, _ = after[version]
        if chip != long_chip:
            raise ValueError("Unexpected chip permutation")
        indices = [index for index, row in enumerate(pairs) if row[chip_key] == version]
        rows = [pairs[index] for index in indices]
        src = np.asarray([row[coord] for row in rows])
        registered = w2.all_world2pix(w1.all_pix2world(src, 0), 0, quiet=True, maxiter=30, tolerance=1e-5)
        used = [i for i, row in enumerate(rows) if id(row) in ids]
        offset, _ = api["registration"](registered[used], b, bdq)
        registered += offset
        by_original = {ids[id(rows[i])]: i for i in used}
        for frozen in (row for row in geometry if row["visit"] == label and row["chip"] == chip):
            ordinal = frozen["ordinal"]
            original = by_original[ordinal]
            cx, cy = frozen["center"]
            if [int(v) for v in np.rint(registered[original])] != [cx, cy]:
                raise ValueError("Frozen component center did not reproduce")
            points = np.asarray(component(bdq, cx, cy))
            if len(points) != frozen["connectedPixels"]:
                raise ValueError("Frozen component shape did not reproduce")
            ymin, ymax = int(points[:, 1].min()), int(points[:, 1].max())
            near = []
            for index, (sx, sy) in enumerate(registered):
                if not np.isfinite([sx, sy]).all() or sy < ymin - 3 or sy > ymax + 3:
                    continue
                distances = (points[:, 0] - sx)**2 + (points[:, 1] - sy)**2
                closest = int(np.argmin(distances))
                distance = float(np.sqrt(distances[closest]))
                if distance > 3:
                    continue
                row = rows[index]
                flux = aperture(api, a, adq, ae, api["pams"][chip], src[index])
                near.append({"catalogIndex": indices[index], "original": index == original,
                             "offsetFromFrozenCenter": [float(sx-cx), float(sy-cy)],
                             "distanceToComponentPixels": distance,
                             "longitudinalFraction": float((points[closest, 1] - ymin)/(ymax-ymin)),
                             "firstCoreFlags": row["firstCoreFlags"], "secondCoreFlags": row["secondCoreFlags"],
                             "shortAperture": flux})
            previous = reference[label, ordinal]
            measured = next((row["shortAperture"] for row in near if row["original"]), None)
            saved = previous.get("apertures", {}).get("5", {})
            if saved.get("status") == "measured" and (measured is None or measured["status"] != "measured" or
                                                   measured["electrons"] != saved["shortElectrons"]):
                raise ValueError("Frozen short reference did not reproduce")
            result.append({"visit": label, "ordinal": ordinal, "sameChipCandidates": near})
    return result


if __name__ == "__main__":
    archive, dependencies, output = map(Path, sys.argv[1:])
    checked(ROOT / "PROTOCOLLO.md", PLAN)
    geometry = json.loads(checked(archive / "BKL046-GO9433-scie-chip-intero-20261203/riscontro.json", GEOMETRY))
    previous = ROOT.parent / "BKL046-GO9433-Scie-Riferimento-Breve-20261210/riscontro.json"
    prior = json.loads(checked(previous, REFERENCE))
    refs = {(row["visit"], row["ordinal"]): row for row in prior["rows"]}
    source = archive / "bkl046-ngc104-go9433-aperture-v762/flux-aperture.py"
    code = checked(source, PROGRAM).decode().split("\none,reg1=visit(", 1)[0]
    sys.argv = [str(source), str(archive / "bkl046-ngc104-go9433-fits-v756"),
                str(archive / "bkl046-ngc104-go9433-short-matches-v757/short-matches.json"),
                str(output), str(dependencies), str(archive / "bkl046-ngc104-go9433-pam-v759")]
    api = {"__name__": "pinned_short_registration", "__file__": str(source)}
    exec(compile(code, str(source), "exec"), api)
    rows = [row for pair in PAIRS for row in compare(api, geometry["observations"], refs, *pair)]
    if len(rows) != len(refs) or {(row["visit"], row["ordinal"]) for row in rows} != refs.keys():
        raise ValueError("Incomplete frozen cohort")
    report = {"schema": "BKL046_GO9433_EXTENDED_TRAIL_MATCH_PROXIMITY_V1", "protocolSha256": PLAN,
              "previousShortReferenceSha256": REFERENCE, "rows": rows,
              "sourcePhysicallyIdentified": False, "nativeExecutions": 0, "scientificClosures": 0}
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(report, writer, sort_keys=True, indent=2, allow_nan=False)
        writer.write("\n")
