from hashlib import sha256
import importlib.util
import json
from pathlib import Path
from statistics import median
import sys


def load(path, pin):
    raw = Path(path).read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Different content at {path}")
    return raw


def module(path, pin, name):
    load(path, pin)
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def main():
    report_pin = "0f49845acc5fd217469c00db120879324ae63f24c2e809d46593a12794d5d26d"
    gradient_pin = "3db17eb7b22d8dbbaa292a9e3eda7faf7b9dadcb29d39c3af807a0b453e861fb"
    ranks_pin = "58c7554264006b4f0b71413b972ef835564216ea5b8d4dc37162ce79db29415a"
    raw, gradient, ranks, output = sys.argv[1:]
    gradient = module(gradient, gradient_pin, "gradient")
    ranks = module(ranks, ranks_pin, "ranks")
    results = []
    for case in json.loads(load(raw, report_pin))["cases"]:
        coords = case["matchedSubtiles"]
        groups = [x for x, _ in coords]
        row = dict(case=case["case"], patch=case["patch"], support=len(coords), regions={})
        for region in ("center", "outer"):
            raw_scores = case[region+"Cross"]["crossInstrument"]
            selected = {ranks.epoch(name) for name in raw_scores}
            residual, n = gradient.holdout(groups, case[region+"Medians"], coords)
            names = case[region]["exposures"]
            order = sorted(range(len(names)), key=lambda i: "-" not in names[i])
            scores, _ = ranks.compare([[v[i] for i in order] for v in residual],
                                      [names[i] for i in order], selected)
            row["regions"][region] = {
                "foldsTrainTest": n,
                "perEpoch": {
                    eid: dict(rawMedian=raw_scores[eid]["median"],
                              residualMedian=median(b[2] for b in scores["cross"] if b[0] == ranks.epoch(eid)),
                              residualPerDECam={b[1]:b[2] for b in scores["cross"] if b[0] == ranks.epoch(eid)})
                    for eid in raw_scores
                }
            }
        results.append(row)
    report = dict(schema="BKL046_ORION_NEW_EPOCHS_COLUMN_RESIDUALS_V1", baselineSha256=report_pin,
                  gradientSha256=gradient_pin, ranksSha256=ranks_pin, results=results,
                  scientificClosures=0, pixInsightStarted=False)
    with Path(output).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write("\n")
    for row in results:
        print(row["case"], row["patch"])
        for region, case in row["regions"].items():
            print(region, {k: round(v["residualMedian"],4) for k,v in case["perEpoch"].items()})


if __name__ == "__main__":
    main()

