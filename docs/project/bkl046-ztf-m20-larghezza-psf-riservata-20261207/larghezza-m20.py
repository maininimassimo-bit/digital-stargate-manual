"""Transfer the Orion Gaussian-width correction to independent M20 exposures."""
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import runpy
from statistics import median
import sys

DRIVER = "56abb715205d4d604bfde207e478b42a649df66e12fd5de74801ac35731fd8d8"
BASELINE = "f7ced88d7603d03aa7579f1f71a092b392cf7c62a95aab5895a48acd92b2babe"
WIDTH_CODE = "c4ebf710cab0f844554600dc64e24ca714b8e666365d2bec4b75c46c97b5789e"
ORION = "f3cfc6ef3222a6bc7a5c1e7cf13d220ba14918fc3abdf5450db9df39e5f5bb15"
SITE = '    shared_sets = [set(pair["measurements"]) for pair in summaries if "measurements" in pair]'


def pinned(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"{path.name}: pin differs")
    return value


def main(census, initial, supplements, orion):
    old = json.loads(pinned(supplements/"riscontro.json", BASELINE))
    external = json.loads(pinned(orion/"riscontro.json", ORION))
    factors = [r["factor"] for axis in external["splits"].values() for fold in axis.values()
               for r in fold["visitWidths"].values()]
    external_factor = median(factors)
    if len(factors) != 16 or external_factor != 1.05:
        raise ValueError("Unexpected frozen reference factor")
    driver = supplements/"misura.py"
    source = pinned(driver, DRIVER).decode()
    if source.count(SITE) != 1:
        raise ValueError("Unexpected M20 instrumentation site")
    helper = orion/"larghezza.py"
    pinned(helper, WIDTH_CODE)
    ops = runpy.run_path(str(helper))
    state = {}

    def record(q, stars, visits):
        np = q["np"]
        if len(visits) != 10 or state:
            raise ValueError("Unexpected visit inventory")
        state.update(np=np, stars={r["id"]: r["sky"] for r in stars},
                     reports={ref: ops["visit_measurements"](q, ref, stars)[0] for ref in sorted(visits)})

    env = {"__name__": "instrumented", "capture_grids": record}
    token = "    capture_grids(q, stars, visits)\n"
    argv = sys.argv
    try:
        exec(compile(source.replace(SITE, token + SITE), str(driver), "exec"), env)
        with redirect_stdout(StringIO()):
            reference = env["main"](census, initial, supplements)
    finally:
        sys.argv = argv
    if reference != old:
        raise ValueError("Frozen wide baseline changed")
    np, stars, reports = (state[k] for k in ("np", "stars", "reports"))
    eligible = set.intersection(*(set(pair["measurements"]) for pair in old["pairs"]))
    if len(eligible) != 30:
        raise ValueError("Unmatched cohort")

    def predictions(ref, subset, factor):
        out = {k: {} for k in ("empirical", "logWidth", "orionFactor", "localFactor")}
        for star in subset:
            r = reports[ref][star]
            if r["status"] != "ok":
                raise ValueError("Unexpected excluded match")
            for name, value in (("empirical", r["empirical"]), ("logWidth", r["grid"][1.]),
                                ("orionFactor", r["grid"][external_factor]), ("localFactor", r["grid"][factor])):
                if value["mag"] is None:
                    raise ValueError("Nonpositive flux on common measured sample")
                out[name][star] = value
        return out

    def compare(subset, picked, methods):
        output = []
        for pair in old["pairs"]:
            a, b = pair["visits"]
            first, second = (predictions(ref, subset, picked.get(ref, 1.)) for ref in (a,b))
            endpoints = {}
            for method in methods:
                aa, bb = ([r[method][i] for i in subset] for r in (first,second))
                residual = np.array([y["mag"]-x["mag"] for x,y in zip(aa,bb,strict=True)])
                endpoints[method] = dict(repeatability=ops["metrics"](np,residual),
                    stampLoss=[float(np.median([r["relativeLoss"] for r in rows])) for rows in (aa,bb)])
            output.append(dict(pair=[a,b], results=endpoints))
        return output

    for pair in old["pairs"]:
        for star, row in pair["measurements"].items():
            for side, ref in zip(("first", "second"), pair["visits"], strict=True):
                fit = reports[ref][star]
                for method, model in (("empirical", fit["empirical"]), ("gaussian", fit["grid"][1.])):
                    if abs(model["mag"]-row[side][method]) > 1e-10:
                        raise ValueError("Frozen flux baseline changed")
    all_pairs = compare(sorted(eligible), {}, ("empirical", "logWidth", "orionFactor"))
    splits = {}
    for axis, coordinate in (("ra",0),("dec",1)):
        ranked = sorted(eligible, key=lambda identifier: (stars[identifier][coordinate], identifier))
        lower, upper = ranked[:15], ranked[15:]
        for name, training, held in (("low",lower,upper),("high",upper,lower)):
            picked = {}
            for ref, visit in reports.items():
                scores = {factor: float(np.median([visit[i]["grid"][factor]["relativeLoss"] for i in training]))
                          for factor in ops["FACTORS"]}
                picked[ref] = min(scores, key=lambda k: (scores[k], abs(1-k)))
            splits[f"{axis}-{name}"] = dict(held=len(held), training=len(training), factors=picked,
                pairs=compare(held, picked, ("empirical", "logWidth", "orionFactor", "localFactor")))
    return dict(schema="BKL046_ZTF_M20_HELDOUT_PSF_WIDTH_TRANSFER_V1", commonStars=len(eligible),
                orionFactor=external_factor, m20BaselineReplayed=True, externalOnlyPairs=all_pairs,
                localFolds=splits, nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    print(json.dumps(main(*(Path(k) for k in sys.argv[1:])), indent=2, sort_keys=True, allow_nan=False))
