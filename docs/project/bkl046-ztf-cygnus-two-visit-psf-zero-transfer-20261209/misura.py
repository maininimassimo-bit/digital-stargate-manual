"""Repeat exact prior Cygnus fits and transfer width corrections between visits."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys
import tempfile


ROOT = Path(__file__).parent
PRIOR = Path("O:/BKL046-ZTF-Cigno-Coppie-PS1-Due-Visite-20261209")
AUTHORITY = "204afcdc55ceecc51b313e44158fb1ddad859241e5f7f8357e3b22b2feff68f5"


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def once(source, old, new):
    if source.count(old) != 1:
        raise ValueError("Frozen instrumentation boundary differs")
    return source.replace(old, new)


INSTRUMENTATION = """
                transfer_cases = []
                for ref, origin in (plan["visits"], plan["visits"][::-1]):
                    held_residuals = []
                    for ident in held:
                        error = control_obs[ref, ident][width] - float(control[ident][1]) + anchor[ref]
                        held_residuals.append(dict(id=ident, common=error, withinVisit=error+delta[ref],
                                                   transferred=error+delta[origin]))
                    pair_residuals = []
                    for pair in width_fits:
                        rf, rb = pair["magnitudes"]
                        fit = pair_obs[ref, pair["faint"]][width]
                        f, b = fit["faintJointMag"], fit["brightJointMag"]
                        error = combined_mag(f, b) - combined_mag(rf, rb) + anchor[ref]
                        pair_residuals.append(dict(id=pair["faint"], separationArcsec=pair["separation"],
                                                   common=error, withinVisit=error+delta[ref],
                                                   transferred=error+delta[origin]))
                    transfer_cases.append(dict(sourceVisit=origin, targetVisit=ref,
                                               targetOffset=delta[ref], transferredOffset=delta[origin],
                                               heldStars=held_residuals, pairs=pair_residuals))
                transfer.append(dict(axis=axis_name, side=k, width=width, byVisit=transfer_cases))
"""


def summarize(rows, key):
    fields = ("common", "withinVisit", "transferred")
    result = []
    for width in (0.9, 1, 1.1):
        for target in sorted({item["targetVisit"] for row in rows for item in row["byVisit"]}):
            candidate = [item[key] for row in rows if row["width"] == width
                         for item in row["byVisit"] if item["targetVisit"] == target]
            if len(candidate) != 4:
                raise ValueError("Unexpected spatial fold count")
            fold_stats = [{name: median(abs(row[name]) for row in fold) for name in fields}
                          for fold in candidate]
            result.append(dict(width=width, targetVisit=target,
                               medianOverFoldsOfMedianAbsoluteResidual={name: median(fold[name] for fold in fold_stats) for name in fields},
                               foldCount=len(candidate), countPerFold=sorted({len(fold) for fold in candidate})))
    return result


def main(args):
    assets, archive, reference, orion, runtime, output = args
    plan = json.loads(pinned(ROOT / "protocollo.json", AUTHORITY))
    pinned(PRIOR / "protocollo.json", plan["priorPlan"])
    prior = pinned(PRIOR / "riscontro.json", plan["priorReceipt"])
    path = PRIOR / "misura.py"
    source = pinned(path, plan["fitSource"]).decode()
    source = once(source, "    folds = []\n", "    folds = []\n    transfer = []\n")
    anchor = "                arms.append(dict(width=width, offsets=delta, pairResults=values))"
    source = once(source, anchor, anchor + "\n" + INSTRUMENTATION)
    source = once(source, '    with output.open("x", encoding="utf-8", newline="\\n") as writer:',
                  '    results["transfer"] = transfer\n'
                  '    with output.open("x", encoding="utf-8", newline="\\n") as writer:')
    results = {}
    scope = dict(__file__=str(path), __name__="frozen_cygnus_transfer", results=results)
    exec(compile(source, str(path), "exec"), scope)
    with tempfile.TemporaryDirectory(prefix="bkl046-cygnus-transfer-") as directory:
        replica = Path(directory) / "replica.json"
        scope["main"](assets, archive, reference, orion, runtime, replica)
        if replica.read_bytes() != prior:
            raise ValueError("Previous observation did not reproduce byte for byte")
    rows = results["transfer"]
    if len(rows) != 12:
        raise ValueError("Unexpected transfer cell count")
    result = dict(schema=plan["schema"], protocolSha256=AUTHORITY, reproducedPriorReceipt=True,
                  pairsSummary=summarize(rows, "pairs"), heldStarsSummary=summarize(rows, "heldStars"),
                  measurements=rows, fourVisitTransferQualified=False, nativeExecutions=0, scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(result, writer, sort_keys=True, indent=2, allow_nan=False)
        writer.write("\n")


if __name__ == "__main__":
    main(tuple(Path(arg) for arg in sys.argv[1:]))
