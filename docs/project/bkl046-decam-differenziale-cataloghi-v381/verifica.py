from hashlib import sha256
from itertools import chain, combinations, product
import json
from math import isclose, isfinite
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).parent
PLAN_SHA256 = "54f6b2bec099e23604749f2e6dac74bc7f7bb54fc97bc9243fe083b022cf8793"
catalogs = ("DELVE", "SkyMapper")


def digest(raw):
    return sha256(raw).hexdigest()


def read(path, pin):
    raw = path.read_bytes()
    if digest(raw) != pin:
        raise ValueError(f"Sorgente difforme: {path.name}")
    return json.loads(raw)


def rows_by_exposure(field, prior):
    matches = field["matches"]
    assert field["accepted"] == len(matches) == 4
    catalog_delta = {sid: mag["delveG"] - mag["smG"] for sid, mag in matches.items()}
    rows = {}
    delves = {}
    for observation in prior:
        sid = observation["gaiaId"]
        if sid not in matches:
            continue
        visit = str(observation["testExp"])
        field_rows = rows.setdefault(visit, {})
        assert sid not in field_rows and observation["testExp"] != observation["catalogExp"]
        raw = observation["raw"]["fixed-0"]
        transformed = raw + catalog_delta[sid]
        assert all(map(isfinite, (raw, transformed)))
        field_rows[sid] = {"DELVE": raw, "SkyMapper": transformed}
        delves[sid] = observation["sourceId"]
    assert set(rows) == set(field["residuals"])
    for visit, residuals in rows.items():
        assert residuals.keys() == matches.keys()
        for reference in catalogs:
            old_key = "decamMinus" + ("Delve" if reference == "DELVE" else reference) + "Median"
            measured = median(item[reference] for item in residuals.values())
            assert isclose(measured, field["residuals"][visit][old_key], abs_tol=1e-12)
    return rows, catalog_delta, set(delves.values())


def subsets(keys):
    keys = sorted(keys)
    return tuple(chain.from_iterable(combinations(keys, n) for n in range(1, len(keys) + 1)))


def contrast(a, a_subset, b, b_subset, ref):
    return median(b[sid][ref] for sid in b_subset) - median(a[sid][ref] for sid in a_subset)


def range_for(values):
    return {"minimum": min(values), "maximum": max(values)}


plan = read(HERE / "protocollo.json", PLAN_SHA256)
sources = {name: read(HERE.parent / source["file"], source["sha256"])
           for name, source in plan["sources"].items()}
references = {row["field"]: row for row in sources["referenceMatches"]["fields"]}
prior = sources["fixedDECamResiduals"]
assert prior["crossFieldSourceAndExposureDisjoint"] is True
left, left_delta, left_delve = rows_by_exposure(references["NGC1291"], prior["train"])
right, right_delta, right_delve = rows_by_exposure(references["NGC253"], prior["test"])
assert len(left) == 3 and len(right) == 1 and set(left).isdisjoint(right)
assert set(left_delta).isdisjoint(right_delta) and left_delve.isdisjoint(right_delve)
right_visit, b = next(iter(right.items()))
records = []
for visit, a in sorted(left.items()):
    groups = tuple(product(subsets(a), subsets(b)))
    gaps = {ref: [contrast(a, aa, b, bb, ref) for aa, bb in groups] for ref in catalogs}
    changes = [sky-delve for sky, delve in zip(gaps["SkyMapper"], gaps["DELVE"], strict=True)]
    records.append({
        "exposures": [visit, right_visit],
        "subsetPairs": len(groups),
        "fullSampleGap": {ref: contrast(a, a, b, b, ref) for ref in catalogs},
        "gapRange": {ref: range_for(values) for ref, values in gaps.items()},
        "pairedCatalogSwitchChangeRange": range_for(changes),
        "minimumPossibleWorstFieldError": {
            ref: min(abs(gap) / 2 for gap in values) for ref, values in gaps.items()
        },
    })
result = {
    "schema": "BKL046_DECAM_PAIRED_REFERENCE_DIFFERENTIAL_RESULT_V1",
    "planSha256": PLAN_SHA256,
    "historicalMediansRecovered": True,
    "comparisons": records,
    "identities": {"fieldsDisjoint": True, "gaiaStarsPerField": 4,
                   "reusedNGC1291Stars": True, "NGC253Exposures": 1},
    "scientificClosures": 0,
    "nativeStarted": False,
}
with Path(sys.argv[1]).open("x", encoding="utf-8", newline="\n") as out:
    json.dump(result, out, sort_keys=True, indent=2, allow_nan=False)
    out.write("\n")