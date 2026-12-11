"""Verify the frozen public cross-tabs. The aggregate contains no catalog rows."""
from hashlib import sha256
import json
from pathlib import Path
import sys

PIN = "87e8d164acdf9374f15b39be2fb95f8181d419d082b9e282e19e3f4d3f9aec1f"
BASELINE = {
    "Orion": {"14.91": (370, 314, 309, 255), "19.5": (404, 345, 339, 283)},
    "M20": {"14.91": (2991, 2921, 2900, 2748), "19.5": (3426, 3355, 3329, 3135)},
}
METRICS = ("completeApertureRadius3", "completeApertureRadius7", "radius7WithCleanAnnulus75Percent")


def require(ok, label):
    if not ok:
        raise ValueError(label)


def verify(path):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == PIN, "Aggregate bytes changed")
    result = json.loads(raw)
    require(result["schema"] == "BKL046_MARS_ZTF_GAIA_DQ_REVIEW_AGGREGATE_V1" and
            result["pixInsightNativeExecution"] is False and
            result["admissionRequested"] is False and result["scientificClosures"] == 0,
            "Aggregate scope differs")
    output = {}
    checked = 0
    for field, criteria in BASELINE.items():
        field_result = {}
        for limit, (population, *expected) in criteria.items():
            row = result["fields"][field][limit]
            require(row["onImage"] == population, "Unexpected population")
            column = []
            for name, rounded_count in zip(METRICS, expected, strict=True):
                value = row["counts"][name]
                both, added, removed, neither = (value[k] for k in ("both", "added", "removed", "neither"))
                require(all(type(n) is int and n >= 0 for n in (both, added, removed, neither)) and
                        both + added + removed + neither == population and
                        both + removed == rounded_count == value["rounded"] and
                        both + added == value["subpixel"], "Cross-tab does not close")
                column.append(value["subpixel"])
                checked += 1
            require(column[0] >= column[1] >= column[2], "Invalid containment relation")
            field_result[limit] = row["counts"][METRICS[-1]]
        output[field] = field_result
    return {"verifiedCrossTabs": checked, "r7AndCleanAnnulus": output, "scientificClosures": 0}


if __name__ == "__main__":
    print(json.dumps(verify(Path(sys.argv[1])), sort_keys=True))

