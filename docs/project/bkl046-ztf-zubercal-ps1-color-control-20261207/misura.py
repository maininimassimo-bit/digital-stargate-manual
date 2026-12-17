"""Compare ZTF and Zubercal after applying the archived PS1 color equation."""
import csv
from hashlib import sha256
from io import StringIO
from itertools import combinations
import json
from pathlib import Path
import sys

ZTF = Path("O:/BKL046-ZTF-Zubercal-Controllo-20261207")
PINS = {
    "priorCode": "202f1df0c29d23e7b6d752d04ad82c76085c847b64bc79cdb682411892b76e77",
    "priorReport": "0413e1e613fe2e04f8c8d11f8611770933cf01460ab50bf1ae3d1d294eba82a3",
    "ztfRetries": "cddd894b11666683db44afd53f1ef0b080a86f81ad7287243371eb8133e317e2",
    "ps1": "097e41976d712b90d5c455895af92e98bc4607607a1902f7501349529d9c3c1e",
}


def pinned(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Unexpected source: {path.name}")
    return raw


def once(source, old, new):
    if source.count(old) != 1:
        raise ValueError("Unexpected parent observation point")
    return source.replace(old, new)


def original_matches():
    report = ZTF / "riscontro-finale.json"
    retries = ZTF / "retry-cataloghi-final.json"
    pinned(report, PINS["priorReport"])
    pinned(retries, PINS["ztfRetries"])
    program = ZTF / "misura.py"
    source = pinned(program, PINS["priorCode"]).decode("utf-8").replace("\r\n", "\n")
    source = once(source, "        visits = {}", "        visits = {}\n        colorTerms = {}\n        matchedSky = {}")
    source = once(source, '                zp = float(ph["MAGZP"])',
                  '                zp = float(ph["MAGZP"])\n'
                  '                if ph["PCOLOR"].strip().casefold() != "g-r":\n'
                  '                    raise ValueError("Unexpected archive color equation")\n'
                  '                colorTerms[ref] = float(ph["CLRCOEFF"])')
    source = once(source, "            use[ref] = {}", "            use[ref] = {}\n            matchedSky[ref] = {}")
    source = once(source, '                accepted_offsets.append(float(offset[i]))',
                  '                accepted_offsets.append(float(offset[i]))\n'
                  '                matchedSky[ref][source] = (float(rows["objra"][i]), float(rows["objdec"][i]))')
    source = once(source, "        pairs = []", "        capture(field, use, colorTerms, matchedSky)\n        pairs = []")
    matches = {}

    def capture(field, use, coefficients, sky):
        matches[field] = (use, coefficients, sky)

    module = {"__name__": "pinned_matcher", "capture": capture}
    exec(compile(source, str(program), "exec"), module)
    module["main"](ZTF, report, retries)
    return matches


def ps1_catalogues(root):
    source = json.loads(pinned(root / "acquisizione-ps1.json", PINS["ps1"]))
    if source["schema"] != "BKL046_ZTF_ZUBERCAL_PS1_COLOR_ACQUISITION_V1":
        raise ValueError("Unexpected PS1 receipt")
    result = {}
    for entry in source["inputs"]:
        raw = pinned(root / entry["file"], entry["sha256"])
        catalogue = list(csv.DictReader(StringIO(raw.decode("utf-8-sig"))))
        if len(catalogue) != entry["rows"]:
            raise ValueError("PS1 roster count differs")
        result[entry["field"]] = {int(row["objID"]): row for row in catalogue}
        if len(result[entry["field"]]) != len(catalogue):
            raise ValueError("Duplicate PS1 identifiers")
    return result


def color_record(row, first_position, second_position, np):
    ra, dec = float(row["raMean"]), float(row["decMean"])
    g, r = float(row["gMeanPSFMag"]), float(row["rMeanPSFMag"])
    ge, re = float(row["gMeanPSFMagErr"]), float(row["rMeanPSFMagErr"])
    color = g - r
    if not (int(row["ng"]) >= 2 and int(row["nr"]) >= 2 and 0 < ge <= .05 and 0 < re <= .05
            and 12 <= g <= 22 and 13 <= r <= 20 and -.5 <= color <= 2):
        return None
    scale = np.cos(np.deg2rad(dec))
    for zra, zdec in (first_position, second_position):
        delta = np.hypot((zra - ra) * scale, zdec - dec) * 3600
        if not np.isfinite(delta) or delta > 1.2:
            return None
    return color


def metric(values, np):
    center = np.median(values)
    return dict(medianMmag=float(center * 1000),
                p90AbsCenteredMmag=float(np.percentile(np.abs(values - center), 90) * 1000))


def run(root, output):
    matches = original_matches()
    import numpy as np
    catalogues = ps1_catalogues(root)
    fields = {}
    for field, (observations, coefficients, coords) in matches.items():
        catalogue = catalogues[field]
        pairs = []
        for first, second in combinations(observations, 2):
            left, right = observations[first], observations[second]
            common = sorted(i for i in left.keys() & right.keys() if left[i][2] == right[i][2])
            filtered = []
            for item in common:
                if item not in catalogue:
                    continue
                color = color_record(catalogue[item], coords[first][item], coords[second][item], np)
                if color is not None:
                    filtered.append((item, color))
            if len(filtered) < 30:
                pairs.append(dict(first=first, second=second, originalCommon=len(common),
                                  validPs1Colors=len(filtered), status="INSUFFICIENT_SUPPORT"))
                continue
            colors = np.array([c for _, c in filtered])
            u, a = np.array([(right[i][0] - left[i][0], right[i][1] - left[i][1]) for i, _ in filtered]).T
            term = (coefficients[second] - coefficients[first]) * colors
            diff_before, diff_after = u - a, u - (a + term)
            p25, p75 = np.percentile(colors, [25, 75])
            low, high = colors <= p25, colors >= p75
            # The higher-minus-lower color comparison is kept separate from the fit quality.
            def color_contrast(values):
                return float((np.median(values[high]) - np.median(values[low])) * 1000)
            pairs.append(dict(first=first, second=second, originalCommon=len(common),
                validPs1Colors=len(filtered), colorP25P75=[float(p25), float(p75)],
                archiveZeroColor=metric(a, np), archiveWithPs1Color=metric(a + term, np), zubercal=metric(u, np),
                residualBefore=metric(diff_before, np), residualAfter=metric(diff_after, np),
                colorTerm=metric(term, np),
                residualRedMinusBlueBeforeMmag=color_contrast(diff_before),
                residualRedMinusBlueAfterMmag=color_contrast(diff_after),
                status="MEASURED"))
        fields[field] = dict(coefficients=coefficients, pairs=pairs)
    report = dict(schema="BKL046_ZTF_ZUBERCAL_PS1_COLOR_CONTROL_V1",
                  sources=PINS, fields=fields,
                  conditionOnSameSourcesBeforeAfter=True, originalPairReportReplayExact=True,
                  independentRawPhotonMeasurements=False, nativeExecutions=0, scientificClosures=0)
    raw = (json.dumps(report, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    if output.exists():
        if output.read_bytes() != raw:
            raise ValueError("Replay differs")
    else:
        with output.open("xb") as writer:
            writer.write(raw)
    print(sha256(raw).hexdigest())


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
