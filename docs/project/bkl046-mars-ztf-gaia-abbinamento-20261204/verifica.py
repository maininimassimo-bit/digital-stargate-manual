from bisect import bisect_left, bisect_right
from collections import Counter
import hashlib
from itertools import chain
import json
import math
from pathlib import Path
import sys
import types
from zipfile import ZipFile

ROOT = Path(sys.argv[1])
INPUT = sys.argv[2]
SOURCE = ROOT / "BKL046-MARS-ZTF-Gaia-controllo-coni-20261204"
VERIFIER_PIN = "126c43e9df13f140be50260bb50a6ecee4abb8ebce44661bdb72fd5ff27a24c2"
PLAN_PIN = "16e25c942c6e409cc0b70bfebcd245d1abf5a8133e5c0a5342054c8b94b9c740"
RADII = (0.05, 0.2, 0.5)
FLAGS = ("true", "t", "1")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read_pin(path, pin):
    raw = path.read_bytes()
    if digest(raw) != pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def distance(a, b):
    ra1, dec1 = map(math.radians, a)
    ra2, dec2 = map(math.radians, b)
    h = math.sin((dec1-dec2)/2)**2 + math.cos(dec1)*math.cos(dec2)*math.sin((ra1-ra2)/2)**2
    return math.degrees(2*math.asin(math.sqrt(max(0, min(1, h)))))*3600


def parse_reference(rows):
    return [(float(row[1]), float(row[0]), source_id, float(row[4]), row[5].lower() in FLAGS,
             row[6].lower() in FLAGS) for source_id, row in rows.items()]


class Reference:
    def __init__(self, rows):
        self.by_dec = sorted(rows)
        self.dec = [row[0] for row in self.by_dec]

    def nearby(self, local, arcsec):
        width = arcsec/3600
        ra, dec = local[:2]
        low, high = bisect_left(self.dec, dec-width), bisect_right(self.dec, dec+width)
        candidates = []
        for candidate in self.by_dec[low:high]:
            ref_dec, ref_ra = candidate[:2]
            separation = distance((ra, dec), (ref_ra, ref_dec))
            if separation <= arcsec:
                candidates.append((candidate, separation))
        return candidates


def match(reference, locals_, arcsec):
    alternatives = [reference.nearby(row, arcsec) for row in locals_]
    demand = Counter(item[0][2] for item in chain.from_iterable(alternatives))
    matches = []
    summary = Counter()
    for local, candidates in zip(locals_, alternatives, strict=True):
        if not candidates:
            summary["unmatched"] += 1
        elif len(candidates) != 1 or demand[candidates[0][0][2]] != 1:
            summary["ambiguous"] += 1
        else:
            (_, _, ref, attr_g, continuous, sampled), separation = candidates[0]
            summary["matched"] += 1
            matches.append(dict(sourceId=ref, arcsec=separation, differenceG=local[2]-attr_g,
                                localSpectrum=local[3], archiveContinuous=continuous, archiveSampled=sampled))
    return dict(counts={name: summary[name] for name in ("matched", "ambiguous", "unmatched")},
                matches=matches)


def fixture_controls():
    reference = Reference([(0, 359.99999, "west", 12, True, True),
                           (0.00005, 50, "near", 13, True, True),
                           (0.00010, 50, "far", 14, True, False)])
    inside = [0.00001, 0, 12, True]
    ambiguous = [50, 0.00007, 13, True]
    absent = [51, 0, 13, True]
    assert match(reference, [inside], .2)["matches"][0]["sourceId"] == "west"
    assert match(reference, [ambiguous], .5)["counts"]["ambiguous"] == 1
    assert match(reference, [inside, inside], .2)["counts"]["ambiguous"] == 2
    assert match(reference, [absent], .5)["counts"]["unmatched"] == 1
    assert distance((0, 89.99999), (180, 89.99999)) < .1
    return ["rightAscensionWrap", "twoCandidateAmbiguity", "reciprocalCollision", "unmatched", "polarDistance"]


def validate_capture(data, cones):
    result = data["cones"]
    if [row["id"] for row in result] != [cone["id"] for cone, _ in cones]:
        raise ValueError("Cone identifiers or order differ")
    for record, (desc, _) in zip(result, cones, strict=True):
        rows = record["rows"]
        if (len(rows) != record["sourceCount"] or not 0 < len(rows) < data["sourceLimit"]
                or sum(row[3] is True for row in rows) != record["withFiniteSpectrum"]):
            raise ValueError("Source counts differ")
        for a, d, g, available in rows:
            if (not all(type(v) in (float, int) and math.isfinite(v) for v in (a, d, g))
                    or not 0 <= a < 360 or not -90 <= d <= 90 or type(available) is not bool
                    or not -2.001 <= g <= desc["magnitudeHigh"]+0.001
                    or distance((a,d), (desc["centerRA"], desc["centerDec"])) > desc["radiusDeg"]*3600+.036):
                raise ValueError("Capture row outside reviewed cone")
    return result


def make_fixture(cones):
    sightings = Counter(key for _, rows in cones for key in rows)
    result = []
    for desc, rows in cones:
        reference = Reference(parse_reference(rows))
        selected = []
        seen = set()
        for key in sorted(rows, key=lambda source_id: (-sightings[source_id], int(source_id))):
            a, d, g = (float(rows[key][i]) for i in (0, 1, 4))
            local = [a, d+.035/3600, g, True]
            if (distance(local[:2], (desc["centerRA"], desc["centerDec"])) > desc["radiusDeg"]*3600
                    or len(reference.nearby(local, .5)) != 1 or key in seen):
                continue
            seen.add(key)
            selected.append(local)
            if len(selected) == 4:
                break
        if len(selected) != 4:
            raise ValueError("Fixture selection too small")
        result.append(dict(id=desc["id"], sourceCount=len(selected), withFiniteSpectrum=len(selected), rows=selected))
    return {"sourceLimit": 50000, "cones": result}


def analyze(cones, data):
    capture = validate_capture(data, cones)
    runs = {}
    for radius in RADII:
        by_cone = {}
        union_by_field = {"Orion": set(), "M20": set()}
        for (desc, refs), item in zip(cones, capture, strict=True):
            result = match(Reference(parse_reference(refs)), item["rows"], radius)
            field = "Orion" if desc["id"] == "Orion" else "M20"
            entries = result["matches"]
            union_by_field[field].update(entry["sourceId"] for entry in entries if entry["localSpectrum"])
            by_cone[desc["id"]] = {
                "counts": result["counts"],
                "withLocalSpectrumAndContinuous": sum(r["localSpectrum"] and r["archiveContinuous"] for r in entries),
                "withLocalSpectrumAndSampled": sum(r["localSpectrum"] and r["archiveSampled"] for r in entries),
                "maxSeparationArcsec": max((r["arcsec"] for r in entries), default=None),
                "maxAbsoluteMagnitudeDifference": max((abs(r["differenceG"]) for r in entries), default=None),
            }
        runs[str(radius)] = dict(perCone=by_cone,
                                 uniqueMatchesWithLocalSpectrum={name: len(ids) for name, ids in union_by_field.items()})
    return runs


def main():
    runtime = types.ModuleType("pinned_cones")
    verifier = read_pin(SOURCE/"verifica.py", VERIFIER_PIN)
    entry, marker, _ = verifier.rpartition(b"print(json.dumps(main(),")
    if not marker:
        raise ValueError("Pinned helper entry point missing")
    original_argv = sys.argv
    try:
        # The pinned helper binds its roots at load time. Neither root is written.
        sys.argv = [original_argv[0], str(ROOT), str(ROOT)]
        exec(compile(entry, "pinned-cone-reader", "exec"), runtime.__dict__)
    finally:
        sys.argv = original_argv
    plan = json.loads(read_pin(SOURCE/"riscontro.json", PLAN_PIN))
    geometry = plan["offlineSearchFootprints"]
    with (ROOT/runtime.SPFC).open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != runtime.PIN:
            raise ValueError("Different SPFC archive")
        stream.seek(0)
        with ZipFile(stream) as archive:
            meta = json.loads(archive.read("gaia-verifica/acquisizione-gaia.json"))
            cones = [runtime.cone(archive, tile) for name in ("Orion", "M20") for tile in meta[name]["tiles"]]
    if [desc for desc, _ in cones] != geometry["Orion"]["cones"] + geometry["M20"]["cones"]:
        raise ValueError("Replayed cones differ from approved study input")
    controls = fixture_controls()
    simulated = INPUT == "--fixture"
    source = None if simulated else Path(INPUT).read_bytes()
    data = make_fixture(cones) if simulated else json.loads(source)
    runs = analyze(cones, data)
    if simulated:
        assert all(all(row["counts"]["matched"] == 4 for row in run["perCone"].values()) for run in runs.values())
        assert all(run["uniqueMatchesWithLocalSpectrum"]["M20"] < 64 for run in runs.values())
    return dict(schema="BKL046_MARS_GAIA_POSITION_MATCH_STUDY_V1", planPin=PLAN_PIN, pinnedVerifier=VERIFIER_PIN,
                fixtureControls=controls, inputMode="SYNTHETIC_GAIA_ROWS" if simulated else "DETACHED_CAPTURE",
                inputSha256=None if simulated else digest(source), radiiSensitivityArcsec=runs,
                nativeProvenanceVerified=False, scientificClosures=0)


print(json.dumps(main(), indent=2, sort_keys=True, allow_nan=False))