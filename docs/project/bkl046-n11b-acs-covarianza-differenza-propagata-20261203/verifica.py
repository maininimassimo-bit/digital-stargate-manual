import json
from hashlib import sha256
from pathlib import Path
import sys


def main(root, runtime, engine, scratch, protocol, destination):
    spec = json.loads(protocol.read_bytes())
    previous = root / "BKL046-N11B-ACS-covarianza-ERR-propagata-20261203"
    contrast = root / "BKL046-N11B-ACS-covarianza-differenza-pose-20261203"

    def read_pinned(path, pin):
        raw = path.read_bytes()
        if sha256(raw).hexdigest() != pin:
            raise ValueError(f"Pin differs: {path.name}")
        return raw

    code = read_pinned(previous / "verifica.py", spec["propagationProgramSha256"])
    old = json.loads(read_pinned(previous / "riscontro.json", spec["propagationReportSha256"]))
    pair_rows = json.loads(read_pinned(contrast / "sintesi.json", spec["pairedCovarianceSha256"]))["comparisons"]
    by_exposure = {}
    for row in pair_rows:
        for name in row["pair"]:
            key = (name, row["chip"])
            models = by_exposure.setdefault(key, {})
            clip = f"clip{row['clip']}"
            if clip in models:
                raise ValueError("Duplicate paired covariance model")
            models[clip] = {"lowerHalfScatter": {"observed": {"lags": row["summary"]["difference"]["lags"]}}}

    source = code.decode("utf-8").replace("\r\n", "\n")
    start = source.index('    sky = {(row["file"], row["chip"])')
    stop = source.index('    source = read_pinned(', start)
    source = source[:start] + "    sky = paired_models\n" + source[stop:]
    scope = {"__name__": "pinned_propagation", "__file__": str(previous / "verifica.py"),
             "paired_models": by_exposure}
    exec(compile(source, scope["__file__"], "exec"), scope)
    scope["main"](root, runtime, engine, scratch, protocol, destination)
    new = json.loads(destination.read_bytes())
    if set(new["fields"]) != set(old["fields"]):
        raise ValueError("Source cohort differs")
    for field in new["fields"]:
        for got, frozen in zip(new["fields"][field], old["fields"][field], strict=True):
            if got["parameters"] != frozen["parameters"] or got["visits"] != frozen["visits"]:
                raise ValueError("Independent ERR or empirical fraction changed")
            for g_visit, f_visit in zip(got["exposures"], frozen["exposures"], strict=True):
                for g, f in zip(g_visit, f_visit, strict=True):
                    for key in ("file", "chip", "fraction", "drizzledErrSd", "diagonalOutputErrSd"):
                        if g[key] != f[key]:
                            raise ValueError("Pinned frame identity or independent ERR changed")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
