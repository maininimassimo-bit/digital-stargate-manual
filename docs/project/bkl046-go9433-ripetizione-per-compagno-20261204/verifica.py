"""Count GO-9433 companion recurrence per pair rather than per exposure."""
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import json
import sys

INPUTS = {
    "shortResolved": ("BKL046-GO9433-coppie-saturazione-fisica-20261203/riscontro.json",
                      "70c78295e1a24d59b1a6011ae05613e84f50eb32dc969516dbe388ef021a4246"),
    "catalogued": ("BKL046-GO9433-compagne-note-per-posa-20261204/riscontro.json",
                   "ae6ec3bdb494b2d60cf5c6c4f396da53878129269691020b0a49d156fecfba3c"),
    "shortControls": ("BKL046-GO9433-controlli-senza-compagno-20261204/riscontro-intervisita.json",
                      "5b6579ea526fbe99085a9f0738ee7c0c69b9ee20844349390b7d3c48e9180f80"),
    "independentPixels": ("BKL046-GO9433-compagno-controllo-567-20261204/riscontro-pixel.json",
                          "083a993573744b2fcaf1588b1dd99326b6c49c89ee7eb454312197504d489479"),
}
VISITS = ("visit01", "visit95")


def load(base):
    result = {}
    for key, (relative, pin) in INPUTS.items():
        raw = (base/relative).read_bytes()
        if sha256(raw).hexdigest() != pin:
            raise ValueError(f"Digest mismatch: {key}")
        body = json.loads(raw)
        if body["scientificClosures"] != 0:
            raise ValueError(f"Unexpected closure: {key}")
        result[key] = body
    return result


def group(rows, identity, available, selected, groups):
    indexed = defaultdict(dict)
    for row in rows:
        key, visit, exposure = identity(row), row["visit"], row["exposure"]
        if visit not in VISITS or (visit, exposure) in indexed[key]:
            raise ValueError("Unexpected visit or repeated exposure")
        indexed[key][visit, exposure] = available(row), selected(row)
    if len(indexed) != groups:
        raise ValueError("Unexpected source roster")
    catalog = []
    for key, exposures in sorted(indexed.items()):
        if len(exposures) != 6:
            raise ValueError("Unexpected visit coverage")
        phases = {}
        for visit in VISITS:
            rows = {e: m for (v, e), m in exposures.items() if v == visit}
            if len(rows) != 3 or any(d and not a for a, d in rows.values()):
                raise ValueError("Invalid detection or visit population")
            phases[visit] = dict(measured=sum(a for a, _ in rows.values()),
                                 selected=sum(d for _, d in rows.values()),
                                 detections=sorted(e for e, (_, flag) in rows.items() if flag))
        catalog.append(dict(identity=list(key), visits=phases))
    return catalog


def recurrence(pairs):
    results = []
    for minimum in range(1, 4):
        eligible = [r for r in pairs if all(r["visits"][v]["measured"] >= minimum for v in VISITS)]
        a, b = [{tuple(q["identity"]) for q in eligible if q["visits"][v]["selected"] >= minimum}
                for v in VISITS]
        results.append(dict(minimumDetectionsPerVisit=minimum, eligible=len(eligible),
                            firstVisit=len(a), secondVisit=len(b), eitherVisit=len(a|b),
                            bothVisits=len(a&b), firstOnly=len(a-b), secondOnly=len(b-a)))
    return results


def main(base, out):
    inputs = load(base)
    resolved = group(inputs["shortResolved"]["rows"], lambda r: tuple(sorted(r["pair"])),
                     lambda r: r["state"] == "MEASURED", lambda r: r.get("detected", False), 11)
    catalogue = group(inputs["catalogued"]["outcomes"], lambda r: (r["sourceOrdinal"], r["catalogueId"]),
                      lambda r: r["state"] != "PRIMARY_STAMP_OUTSIDE", lambda r: r["state"] == "SELECTED", 9)
    control = inputs["shortControls"]
    selected_control = [r for r in control["rows"] if r["selectedPeakOffsetsShortGrid"]]
    sky_matches = {r["sourceOrdinal"] for r in control["crossVisitPeakChecks"] if r["matchesAtOnePixel"]}
    verified = {tuple(r["identity"]): r for r in catalogue if any(
                data["detections"] for data in r["visits"].values())}
    if set(verified) != {(567, 497093)} or sky_matches != {567}:
        raise ValueError("Unexpected cross-reference identity")
    v = verified[567, 497093]
    if {(q["sourceOrdinal"], q["visit"], q["exposure"]) for q in selected_control} != {
            (567, visit, exposure) for visit in VISITS for exposure in v["visits"][visit]["detections"]}:
        raise ValueError("Independent source reconciliation failed")
    pixels = inputs["independentPixels"]["results"]
    if set(pixels) != {"F606W", "F814W"}:
        raise ValueError("Independent reference bands changed")
    for result in pixels.values():
        members = {member["catalogueId"]: member for member in result["members"]}
        if (set(members) != {497093, 5001261} or
                len({tuple(member["peakPixel"]) for member in members.values()}) != 2 or
                any(member["peakFilteredContrast"] <= 0 or member["distancePixels"] >= 1
                    for member in members.values())):
            raise ValueError("Independent pixel confirmation failed")
    result = dict(schema="BKL046_GO9433_OBJECT_LEVEL_RECURRENCE_V1", pins=INPUTS,
        resolvedShortSelection=dict(objects=resolved, recurrence=recurrence(resolved)),
        weakCatalogueSelection=dict(objects=catalogue, recurrence=recurrence(catalogue)),
        controls=dict(nuclei=len(control["controlOrdinals"]), measuredObservations=control["measuredLongObservations"],
                      selectedOccurrences=len(selected_control), independentlySupportedNuclei=1,
                      independentBands=sorted(pixels), positiveCatalogueId=497093),
        scientificClosures=0, nativePixInsightRuns=0, falseSplitRateQualified=False)
    with out.open("x", encoding="utf-8", newline="\n") as f:
        print(json.dumps(result, indent=2, sort_keys=True), file=f)
    print(json.dumps({key: value["recurrence"] for key, value in result.items() if "Selection" in key}))


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
