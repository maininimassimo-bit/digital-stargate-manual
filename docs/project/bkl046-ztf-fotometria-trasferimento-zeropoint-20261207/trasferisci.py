import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from statistics import median
import sys

PINS = {
    "M20": ("f7ced88d7603d03aa7579f1f71a092b392cf7c62a95aab5895a48acd92b2babe",
            "f1c3587bc33f4c4614dde2f6bafeae09d9a9f1177eaed95d178c49966af645c8", 10, 30),
    "Orion": ("54ebcd8844687a58f7118787c1e58acc1e4680059a21e63e0527cd02a752b0d6",
              "98b85bc4c4ccfad644f0db1cec28b6ba984c7e6acba714350ad05bd5a76008b3", 4, 79),
}
METHODS = ("empirical", "gaussian")


def checked(path, expected):
    raw = Path(path).read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Unexpected digest for {path}")
    return raw


def canonical(field, report, table):
    report_pin, catalog_pin, count, sources = PINS[field]
    pairs = json.loads(checked(report, report_pin))["pairs"]
    cat = {row["objID"]: row for row in csv.DictReader(StringIO(checked(table, catalog_pin).decode("utf-8-sig")))}
    images = {}
    for pair in pairs:
        rows = pair["measurements"]
        if field == "Orion":
            rows = {r["id"]: r for r in rows}
        for ref, slot in zip(pair["visits"], ("first", "second"), strict=True):
            if ref in images:
                raise ValueError("Repeated visit")
            errors = {}
            for identifier, row in rows.items():
                ref_mag = float(cat[identifier]["rMeanPSFMag"])
                if ref_mag != row["ps1r"]:
                    raise ValueError("Reference catalog photometry mismatch")
                errors[identifier] = {method: row[slot][method] - ref_mag for method in METHODS}
            images[ref] = errors
    shared = set.intersection(*(set(errors) for errors in images.values()))
    if len(images) != count or len({ref[:8] for ref in images}) != count or len(shared) != sources:
        raise ValueError("Unexpected visit or common star coverage")
    return images, shared, cat


def offsets_by_model(images, stars):
    return {method: median(median(visit[s][method] for s in stars) for visit in images.values())
            for method in METHODS}


def absolute(values, offset=0.):
    return median(abs(value - offset) for value in values)


def evaluate(images, common, catalog, external):
    selectors = {"RA": "raMean", "Dec": "decMean"}
    results = {}
    for axis, coordinate in selectors.items():
        ordered = sorted(common, key=lambda identifier: (float(catalog[identifier][coordinate]), identifier))
        mid = len(ordered) // 2
        folds = ((ordered[:mid], ordered[mid:]), (ordered[mid:], ordered[:mid]))
        axis_results = []
        for train, held in folds:
            if not set(train).isdisjoint(held):
                raise ValueError("Source in both training and evaluation catalog")
            by_method = {}
            for method in METHODS:
                visits = {}
                for ref, image in images.items():
                    local_offset = median(image[i][method] for i in train)
                    actual = [image[i][method] for i in held]
                    visits[ref] = dict(raw=absolute(actual), local=absolute(actual, local_offset),
                                       crossField=absolute(actual, external[method]), localOffset=local_offset)
                by_method[method] = visits
            axis_results.append(dict(training=train, test=held, results=by_method))
        results[axis] = axis_results
    return results


def main(m20_report, m20_catalog, orion_report, orion_catalog):
    fields = {"M20": canonical("M20", m20_report, m20_catalog),
              "Orion": canonical("Orion", orion_report, orion_catalog)}
    if not fields["M20"][1].isdisjoint(fields["Orion"][1]):
        raise ValueError("Overlapping source fields")
    offsets = {field: offsets_by_model(images, stars) for field, (images, stars, _) in fields.items()}
    blocks = {field: evaluate(*fields[field], offsets[external])
              for field, external in (("M20", "Orion"), ("Orion", "M20"))}
    return dict(schema="BKL046_ZTF_PHOTOMETRIC_OFFSET_FIELD_TRANSFER_V1", pins=PINS,
                crossFieldTrainingOffsets=offsets, fields=blocks, nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    print(json.dumps(main(*sys.argv[1:]), indent=2, sort_keys=True, allow_nan=False))