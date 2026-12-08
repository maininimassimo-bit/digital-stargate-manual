"""Summarize paired M20 scores on the same held stars in each fold."""
from collections import Counter
import json
from pathlib import Path
from statistics import median
import sys


def compare(rows, left, right, score):
    deltas = [row[left][score] - row[right][score] for row in rows]
    return {"lower": sum(diff < 0 for diff in deltas),
            "equal": sum(diff == 0 for diff in deltas),
            "higher": sum(diff > 0 for diff in deltas),
            "medianDifference": median(deltas)}


def main(path):
    report = json.loads(path.read_bytes())
    visits = [row for fold in report["folds"] for row in fold["visits"].values()]
    pairs = [row["models"] for fold in report["folds"] for row in fold["photometry"]]
    return {
        "commonStars": report["commonStars"],
        "trainAndTestSizes": [[fold["training"],fold["held"]] for fold in report["folds"]],
        "visitComparisons": len(visits),
        "pairComparisons": len(pairs),
        "wideFactors": dict(sorted(Counter(row["wide"]["factor"] for row in visits).items())),
        "pairSharedFactors": dict(sorted(Counter(row["sharedPair"]["factors"][0] for row in pairs).items())),
        "stamp": {left+"_vs_"+right: compare(visits,left,right,"heldLoss")
                  for left,right in (("wide","narrow"),("wide","nominal"),("narrow","nominal"))},
        "photometry": {score: {left+"_vs_"+right: compare(pairs,left,right,score)
                               for left,right in (("wide","narrow"),("wide","nominal"),
                                                  ("sharedPair","nominal"),("sharedPair","wide"))}
                       for score in ("absoluteMedian","centeredP90")}
    }


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1])),indent=2,sort_keys=True,allow_nan=False))