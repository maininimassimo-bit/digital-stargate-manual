from copy import deepcopy
import ast
from hashlib import file_digest, sha256
import json
from pathlib import Path
from statistics import median
import sys
import warnings
from zipfile import ZipFile


HERE = Path(__file__).parent
LIMIT = .05


def checked(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return value


def archive_data(archive, member, expected):
    with ZipFile(archive) as source:
        if sum(item.filename == member for item in source.infolist()) != 1:
            raise ValueError(f"Archive member ambiguous: {member}")
        data = source.read(member)
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Pin differs: {member}")
    return data


def images_from_archive(plan):
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import FITSFixedWarning, WCS

    bundle = HERE.parent / plan["photometryArchive"]
    helper = archive_data(bundle, "misura-v3.py", plan["photometryCodeSha256"])
    selected = json.loads(archive_data(bundle, "coppie-congelate.json", plan["pairsSha256"]))
    storage = HERE.parent / plan["fitsFolder"]
    acq = json.loads(checked(storage / "acquisizione.json", plan["fitsIndexSha256"]))
    tree = ast.parse(helper, "misura-v3.py")
    funcs = [node for node in tree.body if isinstance(node, ast.FunctionDef)
             and node.name in ("opened", "wcs")]
    if {node.name for node in funcs} != {"opened", "wcs"} or len(funcs) != 2:
        raise ValueError("Archived FITS helper scope differs")
    namespace = {"H": storage, "acq": acq, "file_digest": file_digest, "warnings": warnings,
                 "ctx": {"fits": fits, "WCS": WCS, "FITSFixedWarning": FITSFixedWarning}}
    exec(compile(ast.Module(body=funcs, type_ignores=[]), "misura-v3.py", "exec"), namespace)
    return np, namespace, selected["fields"]


def difference_fit(np, delta, plane, gains, train, triplets):
    innovations = gains[2:, :, :] - 2*gains[1:-1, :, :] + gains[:-2, :, :]
    rhs = delta[2:] - 2*delta[1:-1] + delta[:-2]
    gain_coef, _, rank, sing = np.linalg.lstsq(innovations[triplets], rhs[triplets], rcond=None)
    if rank != 2 or sing[-1] <= 0 or sing[0]/sing[-1] > 1e5:
        return None
    get_gain = gains @ gain_coef
    add_coef, _, rank, sing = np.linalg.lstsq(plane[train], (delta-get_gain)[train], rcond=None)
    if rank != 3 or sing[-1] <= 0 or sing[0]/sing[-1] > 1e5:
        return None
    return plane @ add_coef, get_gain


def score(np, estimates, additive, multiplier, test):
    a, b = estimates
    def norm(a):
        return float(np.sqrt(np.mean(np.square(a[test]))))

    total = additive+multiplier
    a_error, b_error = norm(a-additive), norm(b-multiplier)
    return {"total": norm(a+b-total)/norm(total),
            "additive": a_error/(norm(additive) or norm(total)),
            "multiplicative": b_error/(norm(multiplier) or norm(total))}


def evaluate(source, original, proxy, valid, before):
    if before["status"] != "TESTED":
        return {"status": before["status"]}
    np = source["np"]
    x, y = source["x"], source["y"]
    train, test = valid & source["training"], valid & source["held"]
    triplets = train[:-2] & train[1:-1] & train[2:]
    possible = source["training"][1:-1]
    coverage = float(triplets.sum()/possible.sum())
    plane = np.stack((np.ones_like(x), x, y), axis=-1)
    true_a = source["add_truth"]
    true_b = source["gain_truth"] * original
    zero = np.zeros_like(original)
    truth = {"additive": (true_a, zero), "multiplicative": (zero, true_b), "mixed": (true_a, true_b)}
    out = {}
    for name, anchor in (("reference", proxy), ("oracle", original)):
        scale = np.median(abs(anchor[train]))
        if scale <= 0:
            out[name] = {"status": "NONPOSITIVE_SCALE"}
            continue
        safe = np.where(valid, anchor/scale, 0)
        gain = np.stack((safe, safe*x), axis=-1)
        joint = np.concatenate((plane, gain), axis=-1)
        for method in ("joint", "verticalSecondDifference"):
            key = name+"."+method
            if method == "verticalSecondDifference" and coverage < .5:
                out[key] = {"status": "INSUFFICIENT_TRIPLETS"}
                continue
            cases = {}
            for case, (a, b) in truth.items():
                delta = np.where(valid, a+b, 0)
                if method == "joint":
                    coef, _, rank, sing = np.linalg.lstsq(joint[train], delta[train], rcond=None)
                    estimate = ((plane @ coef[:3], gain @ coef[3:]) if
                                rank == 5 and sing[-1] > 0 and sing[0]/sing[-1] <= 1e5 else None)
                else:
                    estimate = difference_fit(np, delta, plane, gain, train, triplets)
                if estimate is None:
                    break
                cases[case] = score(np, estimate, a, b, test)
            out[key] = ({"status": "MEASURED", "cases": cases} if len(cases) == len(truth)
                        else {"status": "UNIDENTIFIABLE_DESIGN"})
    return {"status": "TESTED", "tripleCoverage": coverage, "methods": out}


def main(destination):
    spec = (HERE / "protocollo.json").read_bytes()
    plan = json.loads(spec)
    archive = HERE.parent / plan["sourceArchive"]
    script = archive_data(archive, "calcola.py", plan["codeSha256"]).decode()
    archive_data(archive, "protocollo.json", plan["protocolSha256"])
    old = json.loads(archive_data(archive, "riscontro.json", plan["referenceSha256"]))
    _, marker, tail = script.partition("iy,ix=np.mgrid")
    definition, cut, loop = tail.partition("\nfields={}")
    body, end, _ = loop.partition("\nreport=")
    if not (marker and cut and end):
        raise ValueError("Frozen replay boundary differs")
    np, images, selection = images_from_archive(plan)
    from collections import Counter
    import statistics
    ns = {"np": np, "images": images, "selection": selection, "Counter": Counter, "statistics": statistics,
          "__name__": "pinned_v307"}
    exec(compile(marker + definition, "v307/calcola.py", "exec"), ns)
    previous = ns["evaluate"]

    def extended(original, ref, valid):
        prior = previous(original, ref, valid)
        return {**prior, "diagnostic": evaluate(ns, original, ref, valid, prior)}

    ns["evaluate"] = extended
    exec(compile("fields={}"+body, "v307/calcola.py", "exec"), ns)
    fields = ns["fields"]
    historical = deepcopy(fields)
    for group in historical.values():
        for row in group["results"]:
            row.pop("diagnostic")
    if historical != old["fields"]:
        raise ValueError("V307 baseline differs")
    items = [row for group in fields.values() for row in group["results"]]
    methods = ("reference.joint", "reference.verticalSecondDifference", "oracle.joint",
               "oracle.verticalSecondDifference")
    totals = {}
    for name in methods:
        candidates = [row["diagnostic"].get("methods", {}).get(name, {}) for row in items]
        mixed = [row["cases"]["mixed"] for row in candidates if row.get("status") == "MEASURED"]
        totals[name] = {"eligible": len(mixed), "planned": len(items),
                        "totalWithin": sum(row["total"] <= LIMIT for row in mixed),
                        "additiveWithin": sum(row["additive"] <= LIMIT for row in mixed),
                        "gainWithin": sum(row["multiplicative"] <= LIMIT for row in mixed),
                        "bothWithin": sum(max(row["additive"], row["multiplicative"]) <= LIMIT for row in mixed),
                        "medianErrors": {key: median(row[key] for row in mixed)
                                         for key in ("total", "additive", "multiplicative")} if mixed else {}}
    result = {"schema": plan["schema"], "protocolSha256": sha256(spec).hexdigest(),
              "v307ReplayExact": True, "fields": fields, "mixedSummary": totals,
              "nativeStarted": False, "scientificClosures": 0}
    with Path(destination).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main(sys.argv[1])
