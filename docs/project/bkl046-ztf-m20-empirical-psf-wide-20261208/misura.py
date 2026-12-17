"""Compare predeclared empirical PSF grids and training objectives in M20."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import tempfile

PLAN_PIN = "12885dfe7066f82de4a5ca36def59bfedeb34f59f12619928d2e043363cc5d0c"


def checked(path, expected):
    value = path.read_bytes()
    if hashlib.sha256(value).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return value


def held_evaluation(np, observed, stars, eligible, refs, pairs, narrow, wide):
    status = Counter()
    usable = set()
    for star in sorted(eligible):
        results = [observed[ref, star][width]["status"] for ref in refs for width in wide]
        status.update(results)
        if all(value == "OK" for value in results):
            usable.add(star)

    def visit_loss(ref, subset, width):
        return float(np.median([observed[ref, star][width]["relativeLoss"] for star in subset]))

    def pair_scores(pair, subset, first, second):
        a, b = pair
        offsets = np.array([observed[b, star][second]["mag"] -
                            observed[a, star][first]["mag"] for star in subset])
        removed = offsets - np.median(offsets)
        return {"absoluteMedian": float(np.median(abs(offsets))),
                "centeredP90": float(np.percentile(abs(removed), 90))}

    def choose(widths, loss):
        return min(widths, key=lambda width: (loss(width), abs(width - 1), width))

    folds = []
    for axis, coordinate in (("ra", 0), ("dec", 1)):
        ranked = sorted(eligible, key=lambda star: (stars[star][coordinate], star))
        sides = [[star for star in group if star in usable] for group in (ranked[:15], ranked[15:])]
        for training_side, training, held in (("low", *sides), ("high", *reversed(sides))):
            if min(len(training), len(held)) < 5:
                raise ValueError("Insufficient supported stars")
            widths = {
                name: {ref: choose(grid, lambda width: visit_loss(ref, training, width)) for ref in refs}
                for name, grid in (("narrow", narrow), ("wide", wide))
            }
            visits = {}
            for ref in refs:
                visits[ref] = {name: {"factor": width, "heldLoss": visit_loss(ref, held, width)}
                               for name, width in (("nominal", 1), ("narrow", widths["narrow"][ref]),
                                                   ("wide", widths["wide"][ref]))}
            photometry = []
            for entry in pairs:
                pair = entry["visits"]
                a, b = pair
                common = choose(wide, lambda width: pair_scores(pair, training, width, width)["absoluteMedian"])
                estimates = (("nominal", 1, 1), ("narrow", widths["narrow"][a], widths["narrow"][b]),
                             ("wide", widths["wide"][a], widths["wide"][b]), ("sharedPair", common, common))
                models = {name: dict(pair_scores(pair, held, first, second), factors=[first, second])
                          for name, first, second in estimates}
                photometry.append({"visits": pair, "models": models})
            folds.append({"axis": axis, "trainingSide": training_side, "training": len(training),
                          "held": len(held), "visits": visits, "photometry": photometry})
    return {"commonStars": len(usable), "modelSupportCounts": dict(status), "folds": folds}


def main(inputs, output):
    root = Path(__file__).resolve().parent
    plan = json.loads(checked(root/"protocollo.json", PLAN_PIN))
    old = root.parent/"BKL046-ZTF-M20-PSF-Empirica-Riservata-20261208"
    driver = old/"verifica.py"
    source = checked(driver,plan["historicalDriverSha256"]).decode()
    expected = checked(old/"riscontro.json",plan["historicalReportSha256"])
    result = {}

    def analyze(np, observed, stars, eligible, refs, pairs):
        result.update(held_evaluation(np, observed, stars, eligible, refs, pairs,
                                      plan["narrowFactors"], plan["wideFactors"]))

    edits = (('for factor in plan["widthFactors"]:', 'for factor in wide_factors:'),
             ('    report = dict(schema=', '    analyze(np, observed, stars, eligible, refs, pairs)\n'
                                           '    report = dict(schema='))
    for before, after in edits:
        if source.count(before) != 1:
            raise ValueError("Historic instrumentation location changed")
        source = source.replace(before, after)
    scope = dict(__name__="wide_empirical_replay", __file__=str(driver),
                 wide_factors=plan["wideFactors"], analyze=analyze)
    exec(compile(source,str(driver),"exec"),scope)
    with tempfile.TemporaryDirectory(prefix="replay-",dir=root) as temp:
        replay = Path(temp)/"history.json"
        scope["main"](inputs,replay)
        if replay.read_bytes() != expected:
            raise ValueError("Historical narrow-grid result changed")
    result.update(schema="BKL046_ZTF_M20_EMPIRICAL_WIDTH_WIDE_RESULT_V1", protocolSha256=PLAN_PIN,
                  historicalReplayExact=True, visits=10, originalStars=30,
                  pairedExposures=5, nativeExecutions=0, scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(result,file,indent=2,sort_keys=True,allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    if len(sys.argv) != 6:
        raise SystemExit("Expected census, initial sources, supplements, Orion, output")
    main(sys.argv[1:5],Path(sys.argv[5]))