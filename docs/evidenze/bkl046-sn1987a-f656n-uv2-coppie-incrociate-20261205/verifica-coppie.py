"""Test all unordered UVIS2 pairs of four fixed SN 1987A exposures."""
import hashlib
from itertools import combinations
import json
from pathlib import Path
import sys

HERE = Path(__file__).parent
PREVIOUS = HERE.parent / "BKL046-F656N-SN1987A-supporto-distinto-20261205"
SOURCE_PIN = "8bf08d1b360053de5069acd96b488e65041c8b38eb9aa382d104a9daf6a9766e"
SNR_REPORT_PIN = "e084e1d1268156703a1af4a17de8c7cb502de49e7c476aa3bb06d05948eb2643"


def pinned(path, digest):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"Pin differs: {path.name}")
    return data


def main():
    runtime, output = sys.argv[1:]
    source_path = PREVIOUS / "verifica-supporto.py"
    source = pinned(source_path, SOURCE_PIN).decode()
    snr_report = HERE.parent / "BKL046-F656N-SN1987A-profilo-SNR20-20261205" / "riscontro.json"
    baseline = json.loads(pinned(snr_report, SNR_REPORT_PIN))
    old = "            observed.append(groups)"
    if source.count(old) != 1:
        raise ValueError("Source trace anchor differs")
    source = source.replace(old, '            capture(loc)\n' + old, 1)
    photos, dates = {}, {}
    processing = {}

    def capture(loc):
        for label in (loc["left"], loc["right"]):
            if label in photos:
                raise ValueError("Exposure repeated")
            photos[label] = loc["photos"][label]
            dates[label] = loc["headers"][label]["date"]
        processing.update(split=loc["p"]["split"], profile=loc["p"], residuals=loc["method"]["residuals"])

    scope = dict(__file__=str(source_path), __name__="sn1987a_uv2_pairs", capture=capture)
    exec(compile(source, str(source_path), "exec"), scope)
    for (folder, pin), expected in zip(scope["CASES"], scope["EXPECTED"][2], strict=True):
        scope["group_sets"](folder, pin, 2, runtime, expected)

    results = []
    for left, right in combinations(sorted(photos), 2):
        a,b = photos[left],photos[right]
        stars = sorted(a.keys() & b.keys())
        stamped = [sid for sid in stars if all("stamp" in cat[sid][3] for cat in (a, b))]
        blocks = {sid:processing["split"](b[sid][3]["xy"]) for sid in stamped}
        training = [sid for sid in stamped if blocks[sid] == 1
                    and all(cat[sid][3]["rate"] / cat[sid][3]["variance"] ** .5 >= 20 for cat in (a, b))]
        support = [sum(i == block for i in blocks.values()) for block in (0,1,2)]
        status = "same_utc_date"
        fits = None
        if dates[left] != dates[right]:
            if len(training) < 20:
                status = "insufficient_profile_training"
            elif min(support[0],support[2]) < 20:
                status = "insufficient_zero_point_or_validation_upper_bound"
            else:
                try:
                    _, fits = processing["residuals"](a,b,processing["profile"])
                except ValueError as exc:
                    if str(exc) != "Insufficient zero-point or residual support":
                        raise
                    status = "insufficient_zero_point_or_validation_after_fit"
                else:
                    status = "frozen_support_passed"
        results.append(dict(exposures=[left,right],dates=[dates[left],dates[right]],common=len(stars),
                            groupsBeforeFit=support,snr20Training=len(training),status=status,fitCounts=fits))
    known = {(0,1): baseline["individualPairTrainingCounts"][0],
             (2,3): baseline["individualPairTrainingCounts"][1]}
    labels = sorted(photos)
    index = {tuple(row["exposures"]):row for row in results}
    for (a,b), count in known.items():
        if index[(labels[a],labels[b])]["snr20Training"] != count:
            raise ValueError("Existing pair support differs")
    report = dict(schema="BKL046_SN1987A_F656N_UVIS2_ALL_FIXED_PAIRS_V1", results=results,
                  priorSnrSha256=SNR_REPORT_PIN, fitAcceptanceCount=sum(x["fitCounts"] is not None for x in results),
                  sourcePositions="first pose uses phase-registered seeds; other three retain original FITS WCS",
                  independenceFromFirstTwoPairs=False, scientificClosures=0)
    with Path(output).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, sort_keys=True, indent=2)
        out.write("\n")
    print(json.dumps(results), flush=True)


if __name__ == "__main__":
    main()