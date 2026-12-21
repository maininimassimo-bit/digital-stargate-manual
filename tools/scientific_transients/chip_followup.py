"""Read a pinned chip-v1 report and retain peaks from one or two references."""

import argparse
import hashlib
import json
import re
from pathlib import Path

from .peak_followup import follow_up
from .peak_pairs import _catalog
from .reference_stability import compare_references

_LIMIT = 16 * 1024 * 1024


def _unique(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError("DUPLICATE_KEY")
        result[key] = value
    return result


def _frame(n):
    return type(n) is int and 0 < n < 2**53


def _invalid(value):
    raise ValueError("NONFINITE")


def _digest(value):
    return type(value) is str and re.fullmatch("[0-9a-f]{64}", value)


def review(data, sha256, references, first, second, radius_arcsec):
    """Frame order and chronology are caller declarations, not inferred from IDs."""
    if type(data) is not bytes or len(data) > _LIMIT:
        raise ValueError("SIZE_OR_TYPE")
    if not _digest(sha256) or hashlib.sha256(data).hexdigest() != sha256:
        raise ValueError("SOURCE_DIGEST")
    if type(references) is not list or len(references) not in (1, 2):
        raise ValueError("REFERENCES")
    ids = references + [first, second]
    if not all(map(_frame, ids)) or len(set(ids)) != len(ids):
        raise ValueError("FRAME_IDS")
    report = json.loads(data.decode("utf-8"), object_pairs_hook=_unique, parse_constant=_invalid)
    if type(report) is not dict or report.get("scientificAcceptance") is not False:
        raise ValueError("DIAGNOSTIC_ONLY")
    rows, pins = report.get("rows"), report.get("pins")
    if type(rows) is not list or not 1 <= len(rows) <= 64 or type(pins) is not dict:
        raise ValueError("REPORT")
    by_pair = {}
    for row in rows:
        if type(row) is not dict or not all(_frame(row.get(k)) for k in ("ref", "obs")):
            raise ValueError("FRAME_IDS")
        key = row["ref"], row["obs"]
        if key[0] == key[1] or key in by_pair:
            raise ValueError("DUPLICATE_OR_SELF_PAIR")
        if not all(_digest(pins.get(str(n))) for n in key):
            raise ValueError("FRAME_DIGEST")
        peaks = row.get("peaks")
        _catalog(peaks)
        by_pair[key] = peaks
    selected = []
    for ref in references:
        for obs in (first, second):
            if (ref, obs) not in by_pair:
                raise ValueError("MISSING_PAIR")
            selected.append({"ref": ref, "obs": obs, "peaks": by_pair[ref, obs]})
    if len({pins[str(n)] for n in ids}) != len(ids):
        raise ValueError("REUSED_IMAGE")
    stability = compare_references(selected, radius_arcsec) if len(references) == 2 else None
    results = []
    for ref in references:
        catalogs = [[dict(p, temporalFlag=None) for p in by_pair[ref, obs]]
                    for obs in (first, second)]
        results.append(follow_up(ref, first, second, *catalogs, radius_arcsec))
    return {
        "sourceSha256": sha256, "frameDigests": {str(n): pins[str(n)] for n in ids},
        "followUp": results, "stability": stability, "automaticRejection": False,
        "scientificAcceptance": False, "externalSubmission": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("sha256")
    parser.add_argument("--reference", type=int, action="append", required=True)
    parser.add_argument("--first", type=int, required=True)
    parser.add_argument("--second", type=int, required=True)
    parser.add_argument("--radius-arcsec", type=float, required=True)
    args = parser.parse_args()
    with args.source.open("rb") as stream:
        data = stream.read(_LIMIT + 1)
    result = review(data, args.sha256, args.reference, args.first, args.second, args.radius_arcsec)
    print(json.dumps(result, allow_nan=False, sort_keys=True))


if __name__ == "__main__":
    main()
