from collections import Counter
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import runpy
import sys

CODE_SHA = "c275b936b3c5851ae90bc9d7c881812987b47b1f6bf8c9d3717fc3fec83313ff"
CONTROL_SHA = "cb46c7677d2dc9257e40c75e2f036c6b40deb9e623a62a0e51b108be1228a63b"
STELLAR_CODE_SHA = "8d14a444e8982151e6fc89fa847dafa98c366473fdb5a45417aa59e698bb3aaa"


def pin(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Unexpected digest for {path.name}")
    return data


def main(folder):
    source = folder / "fit-congiunto-stack.py"
    stellar_source = folder / "stelle-orione.py"
    pin(source, CODE_SHA)
    pin(stellar_source, STELLAR_CODE_SHA)
    reference = json.loads(pin(folder / "riscontro-fit-congiunto.json", CONTROL_SHA))
    names = ("ritagli", "profondita.json", "metadati-2019.csv", "ps1.csv", "iniezioni-cieche.json",
             "psf", "posizioni-note.json", "bilineare.json", "composta.json", "stack.json")
    sys.argv[1:] = [str(folder / name) for name in names]
    capture = StringIO()
    with redirect_stdout(capture):
        measure = runpy.run_path(str(source))
    if json.loads(capture.getvalue()) != reference:
        raise ValueError("M20 blank-stamp control changed")
    stellar = runpy.run_path(str(stellar_source))
    np = measure["np"]
    stars = stellar["catalogue"](np, measure["csv_rows"](folder / "ps1.csv", "ps1"))
    if len({s["id"] for s in stars}) != len(stars):
        raise ValueError("Duplicated reference source")
    visits = {pair[side]["ref"]: pair[side] for pair in measure["pairs"] for side in ("bright", "dark")}
    if len(visits) != 10:
        raise ValueError("Changed M20 visit roster")
    # Keep the Orion stellar estimator, supplying the pinned M20 visit data.
    measure["visit"] = visits.__getitem__
    reports = {}
    strict = {}
    for ref in sorted(visits):
        reports[ref], strict[ref] = stellar["visit_measurements"](measure, ref, stars)
    summaries, all_members = [], set()
    for pair in reference["pairs"]:
        first, second = sorted((pair["bright"], pair["dark"]))
        rows = []
        for star in stars:
            a = reports[first][star["id"]]
            b = reports[second][star["id"]]
            if a["status"] == b["status"] == "ok":
                rows.append(dict(id=star["id"], ps1r=star["r"], first=a["magnitudes"], second=b["magnitudes"]))
        all_members.update(row["id"] for row in rows)
        by_method = {}
        for method in ("empirical", "gaussian"):
            differences = np.array([row["second"][method] - row["first"][method] for row in rows])
            by_method[method] = stellar["metrics"](np, differences) if len(differences) else None
        summaries.append(dict(visits=[first, second], commonStars=len(rows), measurements=rows,
                              byMethod=by_method, enoughStarsForComparison=len(rows) >= 20,
                              statuses={ref: dict(Counter(item["status"] for item in reports[ref].values()))
                                        for ref in (first, second)}))
    shared = set.intersection(*({row["id"] for row in pair["measurements"]} for pair in summaries))
    return dict(schema="BKL046_M20_REAL_STAR_PSF_TRANSFER_V1", codeSha256=CODE_SHA,
                stellarCodeSha256=STELLAR_CODE_SHA, controlSha256=CONTROL_SHA,
                blankControlReplayed=True, inputStars=len(stars), pairs=summaries,
                distinctStars=len(all_members), sharedAcrossAllPairs=len(shared),
                rejectedWithBlankMask=strict, allowedSourceMaskBits=[1, 11],
                nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1])), indent=2, sort_keys=True, allow_nan=False))