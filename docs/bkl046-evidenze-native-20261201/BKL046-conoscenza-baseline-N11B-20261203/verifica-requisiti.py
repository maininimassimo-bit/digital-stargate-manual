from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys


def main():
    source = Path(sys.argv[1])
    expected = "8af93351b8a02303e5bf5fe5978d0952aea6a5d9868f023abb38fdaeb2671f87"
    data = source.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError("Requirements ledger differs")
    rows = list(csv.DictReader(data.decode("utf-8-sig").splitlines(keepends=True)))
    by_id = {row["Requisito"]: row for row in rows}
    if len(rows) != len(by_id) or len(rows) != 4920:
        raise ValueError("Incomplete requirement census or duplicate exact keys")
    folded = defaultdict(list)
    for name in sorted(by_id):
        folded[name.casefold()].append(name)
    targets = ("DrizzleIntegration", "DynamicPSF", "MultiscaleGradientCorrection",
               "SpectrophotometricColorCalibration")
    keys = [f"process:{name}" for name in targets]
    print(json.dumps(dict(sourceSha256=expected, size=len(data), exactIds=len(by_id),
        caseFoldedIds=len(folded), caseFoldCollisions=[names for names in folded.values() if len(names)>1],
        typeCounts=Counter(row["Tipo"] for row in rows), historicalDispositions=Counter(row["Disposizione"] for row in rows),
        linkedProcessRows=[dict(id=key, historicalDisposition=by_id[key]["Disposizione"],
                 rowSha256V600=by_id[key]["SHA256 riga matrice v600"]) for key in keys])))


if __name__ == "__main__":
    main()

