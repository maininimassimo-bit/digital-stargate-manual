"""Estimate a diffuse-signal mask from disjoint auxiliary exposure pairs."""
from collections import Counter
from hashlib import sha256
import json
from math import sqrt
from pathlib import Path
import sys


def checked(path, expected):
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == expected, path
    return raw


def select_auxiliary(pairs, science):
    used = set(science)
    auxiliary = []
    for pair in pairs:
        if used.isdisjoint(pair):
            auxiliary.append(pair)
            used.update(pair)
            if len(auxiliary) == 2:
                return tuple(auxiliary)
    return None


def mask_from_auxiliary(np, design, estimates, adjacent, threshold):
    centered = []
    for row in estimates:
        coef, _, rank, _ = np.linalg.lstsq(design, row, rcond=None)
        assert rank == 3
        residual = row - design @ coef
        residual -= np.median(residual)
        scale = 1.4826 * np.median(abs(residual))
        if not np.isfinite(scale) or scale <= 0:
            return None
        centered.append(residual / scale)
    seed = (centered[0] > threshold) & (centered[1] > threshold)
    contaminated = np.any(adjacent[:, seed], axis=1)
    return ~contaminated


def support(np, mask, folds, design, settings):
    counts = [(int((mask & fold).sum()), int((mask & ~fold).sum())) for fold in folds.values()]
    if any(min(count) < settings["minCellsPerSplitSide"] for count in counts):
        return False
    matrices = [design[mask]] + [design[mask & fold] for fold in folds.values()]
    return all(np.linalg.cond(matrix) <= settings["maxCondition"] for matrix in matrices)


def metric(np, difference, flux_projection, gram, energy, sensitivity):
    flux = float(flux_projection[:len(difference)] @ difference)
    shape = sqrt(float(difference @ gram[:len(difference), :len(difference)] @ difference) / energy)
    return dict(relativeFluxError=flux, relativeL2=shape, passed=max(abs(flux), shape) <= sensitivity)


def main():
    root, setup, source, runtime, output = map(Path, sys.argv[1:])
    pp = root / "protocollo.json"
    protocol = json.loads(pp.read_bytes())
    ns = {"__name__": "verified_helper"}
    exec(compile(checked(setup, protocol["setupSha256"]), str(setup), "exec"), ns)
    ctx = ns["context"](source, runtime)
    np = ctx["np"]
    assert np.__version__ == "2.3.5"
    settings = protocol["settings"]
    design = ctx["design"][:, :3]
    pixel_basis = ctx["basis"][ctx["common"], :3]
    gram = pixel_basis.T @ pixel_basis
    coords = np.asarray([(g[0].start, g[1].start) for g in ctx["groups"]])
    adjacency = np.max(abs(coords[:, None] - coords[None]), axis=-1) <= ctx["cell"]
    pairs = sorted({(p["referenceIndex"], p["targetIndex"]) for p in ctx["original"]["cases"]})
    assert len(pairs) == 72 and all(a != b for a, b in pairs)
    bins = {}
    for a, b in pairs:
        delta = ctx["images"][b] - ctx["images"][a]
        bins[a, b] = [delta[g][ok] for g, ok in zip(ctx["groups"], ctx["support"], strict=True)]
    medians = ctx["medians"]
    before = {p: medians(rows) for p, rows in bins.items()}
    results = []
    for name, template in ctx["templates"].items():
        signal = template["bins"]
        injected = {p: medians(v + s for v, s in zip(rows, signal, strict=True)) for p, rows in bins.items()}
        truth = np.asarray([np.max(s) for s in signal]) >= (
            settings["contaminationPeakFraction"] * ctx["p"]["injectionPeakADU"])
        aperture = template["aperture"]
        proxy = pixel_basis[aperture].sum(axis=0) / template["samples"][aperture].sum()
        energy = float(template["samples"] @ template["samples"])
        for science in pairs:
            extra = select_auxiliary(pairs, science)
            row = dict(profile=name, science=list(science), auxiliary=extra)
            results.append(row)
            if extra is None:
                row.update(state="NO_DISJOINT_AUXILIARY")
                continue
            assert len(set(science + extra[0] + extra[1])) == 6
            m0 = mask_from_auxiliary(np, design, [before[p] for p in extra],
                                     adjacency, settings["positiveThresholdMAD"])
            m1 = mask_from_auxiliary(np, design, [injected[p] for p in extra],
                                     adjacency, settings["positiveThresholdMAD"])
            if m0 is None or m1 is None:
                row.update(state="UNDEFINED_AUXILIARY_SCALE")
                continue
            row.update(beforeKept=int(m0.sum()), afterKept=int(m1.sum()), contaminated=int(truth.sum()),
                       contaminatedAfterKept=int((m1 & truth).sum()), cleanAfterExcluded=int((~m1 & ~truth).sum()),
                       changedCells=int((m0 != m1).sum()))
            if not all(support(np, mask, ctx["folds"], design, settings) for mask in (m0, m1)):
                row.update(state="INSUFFICIENT_SPATIAL_SUPPORT")
                continue
            row.update(state="EVALUABLE", models={})
            for mode, n in (("offset", 1), ("plane", 3)):
                matrix = design[:, :n]

                def fit(data, where):
                    coeff, _, rank, _ = np.linalg.lstsq(matrix[where], data[where], rcond=None)
                    assert rank == n
                    return coeff

                after = fit(injected[science], m1)
                dynamic = fit(before[science], m0) - after
                fixed = fit(before[science], m1) - after
                row["models"][mode] = {
                    policy: metric(np, difference, proxy, gram, energy, ctx["p"]["sensitivity"])
                    for policy, difference in (("dynamic", dynamic), ("fixedAfter", fixed))
                }
    assert len(results) == 504
    summary = {}
    for name in ctx["templates"]:
        all_rows = [row for row in results if row["profile"] == name]
        active = [row for row in all_rows if row["state"] == "EVALUABLE"]
        masks = [row for row in all_rows if "contaminatedAfterKept" in row]
        summary[name] = dict(states=dict(Counter(r["state"] for r in all_rows)),
                             medianContaminatedKept=float(np.median([r["contaminatedAfterKept"] for r in masks])) if masks else None,
                             passCounts={f"{model}:{policy}": sum(r["models"][model][policy]["passed"] for r in active)
                                         for model in ("offset", "plane") for policy in ("dynamic", "fixedAfter")})
    report = dict(schema=protocol["schema"], protocolSha256=sha256(pp.read_bytes()).hexdigest(),
                  summary=summary, trials=results, nativeExecutions=0, scientificClosures=0,
                  independentPhysicalFields=1, signalInjectedOnAlignedGrid=True)
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")
    print(json.dumps(summary, sort_keys=True))


if __name__ == "__main__":
    main()
