"""Transfer a ZTF width-dependent scalar between two disjoint archived fields."""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

SOURCES = {
    "Cigno": ("3686b43a3113e55c38caf746a035fdbb425abb43cc9b7d525e64e2ac8af21579",
              "transferMeasurements", 21),
    "Orione": ("414a2de70dd67b615f55a62d21e4d622c9ae7364c8844d4ec8e3db22a85701bd",
               "pairedMeasurements", 15),
}
WIDTHS = (0.9, 1, 1.1)
BANDS = ((2, 3), (3, 4.5), (4.5, 6))


def load(path, spec):
    digest, key, num_pairs = spec
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Frozen source differs: {path}")
    fits = {}
    identities = set()
    for arm in json.loads(raw)[key]:
        for row in arm["byVisit"]:
            index = (arm["width"], row["target"], arm["axis"], arm["side"])
            if index in fits or len(row["pairs"]) != num_pairs:
                raise ValueError("Frozen cohort differs")
            pairs = {r["id"]: r for r in row["pairs"]}
            controls = {r["id"]: r for r in row["heldStars"]}
            if len(pairs) != num_pairs or len(controls) != len(row["heldStars"]) or pairs.keys() & controls.keys():
                raise ValueError("Fold pairs or controls differ")
            shifts = [r["withinVisit"] - r["common"] for r in controls.values()]
            if len(shifts) < 20 or max(shifts) - min(shifts) > 1e-10:
                raise ValueError("Within-visit offset is not scalar")
            fits[index] = (median(shifts), pairs, controls)
            identities.update(pairs.keys() | controls.keys())
    visits = sorted({i[1] for i in fits})
    folds = sorted({i[2:] for i in fits})
    if len(visits) != 4 or len(folds) != 4 or len(fits) != 48 or {i[0] for i in fits} != set(WIDTHS):
        raise ValueError("Expected complete four-visit support")
    return fits, visits, folds, identities


def by_object(fits, width, visit, folds, arm, donor):
    values = defaultdict(list)
    separation = {}
    for fold in folds:
        for ident, row in fits[(width, visit, *fold)][arm].items():
            values[ident].append(tuple(abs(v) for v in
                                      (row["common"], row["common"] + donor, row["transferred"])))
            if arm == 1:
                separation[ident] = row["separationArcsec"]
    return {ident: tuple(median(v) for v in zip(*rows)) for ident, rows in values.items()}, separation


def summarize(rows, baselines):
    samples = list(rows.values())
    if not samples or rows.keys() != baselines.keys():
        raise ValueError("Matched support changed")
    return dict(objects=len(rows), common=median(v[0] for v in samples),
                external=median(v[1] for v in samples), internal=median(v[2] for v in samples),
                nominal=median(baselines.values()),
                externalMinusCommon=median(v[1] - v[0] for v in samples),
                externalMinusInternal=median(v[1] - v[2] for v in samples),
                externalMinusNominal=median(v[1] - baselines[k] for k, v in rows.items()))


def main(cygnus, orion, report):
    fields = {name: load(path, SOURCES[name]) for name, path in zip(SOURCES, (cygnus, orion))}
    if fields["Cigno"][3] & fields["Orione"][3]:
        raise ValueError("Donor and target identifiers overlap")
    comparisons = []
    for target, donor in (("Cigno", "Orione"), ("Orione", "Cigno")):
        fits, visits, folds, _ = fields[target]
        donor_fits, donor_visits, donor_folds, _ = fields[donor]
        for width in (0.9, 1.1):
            offsets = {v: median(donor_fits[(width, v, *f)][0] for f in donor_folds)
                       for v in donor_visits}
            external_shift = median(offsets.values())
            by_visit = []
            for visit in visits:
                pair_values, sep = by_object(fits, width, visit, folds, 1, external_shift)
                isolated_values, _ = by_object(fits, width, visit, folds, 2, external_shift)
                pair_baseline, _ = by_object(fits, 1, visit, folds, 1, 0)
                isolated_baseline, _ = by_object(fits, 1, visit, folds, 2, 0)
                strata = []
                for lo, hi in BANDS:
                    subset = {k: v for k, v in pair_values.items()
                              if lo <= sep[k] < hi or hi == 6 and sep[k] == hi}
                    strata.append(dict(bounds=[lo, hi], **summarize(subset, {k: pair_baseline[k][0] for k in subset})))
                by_visit.append(dict(visit=visit, pairs=summarize(pair_values, {k:v[0] for k,v in pair_baseline.items()}),
                                     isolated=summarize(isolated_values, {k:v[0] for k,v in isolated_baseline.items()}),
                                     strata=strata))
            comparisons.append(dict(target=target, donor=donor, width=width, donorOffsets=offsets,
                                    externalShift=external_shift, byVisit=by_visit))
    minimum = 3
    support = all(s["objects"] >= minimum for c in comparisons
                  for visit in c["byVisit"] for s in visit["strata"])
    record = dict(schema="BKL046_ZTF_EXTERNAL_FIELD_SCALAR_TRANSFER_V1",
                  sources={name: spec[0] for name, spec in SOURCES.items()},
                  comparisons=comparisons, minimumPairsPerStratum=minimum, supportMetBothFields=support,
                  crossFieldQualified=False, absoluteFluxQualified=False, nativeExecutions=0)
    with report.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(record, writer, sort_keys=True, indent=2, allow_nan=False)
        writer.write("\n")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
