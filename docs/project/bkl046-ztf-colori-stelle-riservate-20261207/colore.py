import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from statistics import median
import sys

PINS = {
    "M20Stars": "f7ced88d7603d03aa7579f1f71a092b392cf7c62a95aab5895a48acd92b2babe",
    "OrionStars": "54ebcd8844687a58f7118787c1e58acc1e4680059a21e63e0527cd02a752b0d6",
    "M20Colors": "d69fc10191dda5478d2ad51147657d12897a9e0d7258c5ccc6e3e1473784bae4",
    "OrionColors": "3a47fa01ce3b0c976bea88f81075e96e441596306cca86f827018cab0ebc79c6",
    "headers": "14582eacab5a84417b01e2da44b4b4ecffb4fcc30fe29f8e6db2240b0a06612a",
}
METHODS = ("empirical", "gaussian")


def checked(path, key):
    raw = Path(path).read_bytes()
    if sha256(raw).hexdigest() != PINS[key]:
        raise ValueError(f"{key} changed")
    return raw


def colour(row):
    try:
        g, r, sg, sr = (float(row[key]) for key in
                         ("gMeanPSFMag", "rMeanPSFMag", "gMeanPSFMagErr", "rMeanPSFMagErr"))
    except ValueError:
        return None
    if 0 < g < 30 and 0 < r < 30 and 0 < sg <= .05 and 0 < sr <= .05:
        return g - r
    return None


def roster(field, report, colours):
    pairs = json.loads(checked(report, field + "Stars"))["pairs"]
    cat = {row["objID"]: row for row in csv.DictReader(StringIO(
        checked(colours, field + "Colors").decode("utf-8-sig")))}
    images = {}
    for pair in pairs:
        rows = pair["measurements"]
        if field == "Orion":
            rows = {r["id"]: r for r in rows}
        for ref, slot in zip(pair["visits"], ("first", "second"), strict=True):
            images[ref] = {i: row[slot] | {"reference": row["ps1r"]} for i, row in rows.items()}
    common = set.intersection(*(set(visit) for visit in images.values()))
    accepted = {i: colour(cat[i]) for i in common if i in cat and colour(cat[i]) is not None}
    if not (len(accepted) >= 20 and all(
            image[i]["reference"] == float(cat[i]["rMeanPSFMag"])
            for i in accepted for image in images.values())):
        raise ValueError("Too few valid colors or inconsistent reference source")
    return images, accepted, cat, len(common)


def heldout(training, testing, slope):
    offset = median(y - slope * x for x, y in training)
    errors = [abs(y - (offset + slope * x)) for x, y in testing]
    return dict(medianAbsolute=median(errors), offset=offset, slope=slope)


def compare(images, colors, catalog, header):
    if set(header) != set(images):
        raise ValueError("Incomplete visit coefficient roster")
    result = {}
    for axis, key in (("ra", "raMean"), ("dec", "decMean")):
        ordered = sorted(colors, key=lambda identifier: (float(catalog[identifier][key]), identifier))
        mid = len(ordered) // 2
        folds = ((ordered[:mid], ordered[mid:]), (ordered[mid:], ordered[:mid]))
        rows = []
        for train, held in folds:
            if not set(train).isdisjoint(held):
                raise ValueError("Training source in validation set")
            by_method = {}
            for method in METHODS:
                visits = {}
                for ref, image in images.items():
                    def data(ids):
                        return [(colors[i], image[i][method] - image[i]["reference"]) for i in ids]
                    a, b = data(train), data(held)
                    slopes = [(y2 - y1) / (x2 - x1) for n, (x1, y1) in enumerate(a)
                              for x2, y2 in a[n+1:] if abs(x2 - x1) >= .1]
                    # Residual convention is measured minus PS1; adding the FITS term subtracts
                    # the corresponding negative slope from that residual.
                    visits[ref] = dict(offsetOnly=heldout(a, b, 0.),
                                       publishedColor=heldout(a, b, -header[ref]["coefficient"]),
                                       fittedColor=heldout(a, b, median(slopes)))
                by_method[method] = visits
            rows.append(dict(training=train, validation=held, results=by_method))
        result[axis] = rows
    return result


def main(m20_report, m20_colors, orion_report, orion_colors, headers):
    coeff = json.loads(checked(headers, "headers"))
    groups = {}
    for field, report, table in (("M20", m20_report, m20_colors), ("Orion", orion_report, orion_colors)):
        images, colors, cat, common = roster(field, report, table)
        groups[field] = dict(commonStars=common, acceptedColours=len(colors), exposures=len(images),
                             comparison=compare(images, colors, cat, coeff[field]))
    return dict(schema="BKL046_ZTF_HELDOUT_STELLAR_COLOUR_V1", fields=groups, pins=PINS,
                nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    print(json.dumps(main(*sys.argv[1:]), indent=2, sort_keys=True, allow_nan=False))