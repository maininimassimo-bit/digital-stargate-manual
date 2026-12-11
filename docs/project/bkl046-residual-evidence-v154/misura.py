"""Measure sensitivity of the auxiliary mask while the science signal stays at 2 ADU."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys


def read(path, expected):
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == expected, path
    return raw


def load(path, expected):
    scope = {"__name__": "verified_helper"}
    exec(compile(read(path, expected), str(path), "exec"), scope)
    return scope


def main():
    root, previous, setup, source, runtime, output = map(Path, sys.argv[1:])
    pp = root / "protocollo.json"
    p = json.loads(pp.read_bytes())
    baseline = json.loads(read(previous / "riepilogo.json", p["previousReport"]))
    controls = json.loads(read(previous / "protocollo.json", p["previousProtocol"]))
    operations = load(previous / "misura.py", p["previousScript"])
    ctx = load(setup, controls["setupSha256"])["context"](source, runtime)
    np = ctx["np"]
    assert np.__version__ == "2.3.5"
    settings = controls["settings"]
    design = ctx["design"][:, :3]
    pixel = ctx["basis"][ctx["common"], :3]
    gram = pixel.T @ pixel
    sensitivity = ctx["p"]["sensitivity"]
    coords = np.asarray([(g[0].start, g[1].start) for g in ctx["groups"]])
    adjacency = np.max(abs(coords[:, None] - coords[None]), axis=-1) <= ctx["cell"]
    pairs = sorted({(item["referenceIndex"], item["targetIndex"]) for item in ctx["original"]["cases"]})
    expected = {(r["profile"], tuple(r["science"])): r for r in baseline["trials"]}
    assert len(expected) == 7 * len(pairs) == 504
    chosen = {science: operations["select_auxiliary"](pairs, science) for science in pairs}
    assert all(aux is not None for aux in chosen.values())
    patterns = sorted(set(chosen.values()))
    auxiliary_pairs = {pair for pattern in patterns for pair in pattern}
    bins = {}
    for a, b in pairs:
        delta = ctx["images"][b] - ctx["images"][a]
        bins[a, b] = [delta[g][ok] for g, ok in zip(ctx["groups"], ctx["support"], strict=True)]
    medians = ctx["medians"]
    before = {key: medians(data) for key, data in bins.items()}
    science_peak = ctx["p"]["injectionPeakADU"]
    assert science_peak == p["sciencePeakADU"]

    def fit(data, mask, terms):
        matrix = design[:, :terms]
        coeff, _, rank, _ = np.linalg.lstsq(matrix[mask], data[mask], rcond=None)
        assert rank == terms
        return coeff

    def select(pattern, values):
        mask = operations["mask_from_auxiliary"](
            np, design, [values[pair] for pair in pattern], adjacency, settings["positiveThresholdMAD"])
        assert mask is not None
        return mask

    natural = {pat: select(pat, before) for pat in patterns}
    rows = []
    for name, template in ctx["templates"].items():
        signal = template["bins"]
        aperture = template["aperture"]
        flux = pixel[aperture].sum(axis=0) / template["samples"][aperture].sum()
        energy = float(template["samples"] @ template["samples"])
        contaminated = np.asarray([np.max(s) for s in signal]) >= (
            settings["contaminationPeakFraction"] * science_peak)
        at_science = {pair: medians(x + s for x, s in zip(data, signal, strict=True))
                      for pair, data in bins.items()}
        for height in p["auxiliaryPeaksADU"]:
            contrast = height / science_peak
            values = {pair: medians(x + contrast * s for x, s in zip(bins[pair], signal, strict=True))
                      for pair in auxiliary_pairs}
            derived = {pat: select(pat, values) for pat in patterns}
            supported = {pat: all(operations["support"](np, m, ctx["folds"], design, settings)
                                  for m in (derived[pat], natural[pat])) for pat in patterns}
            for science, pat in chosen.items():
                m0, m1 = natural[pat], derived[pat]
                previous_row = expected[name, science]
                assert pat == tuple(map(tuple, previous_row["auxiliary"]))
                row = dict(profile=name, science=list(science), auxiliary=pat, auxiliaryPeakADU=height,
                           excluded=int((~m1).sum()), missed=int((m1 & contaminated).sum()),
                           contaminated=int(contaminated.sum()), originalMaskChanged=int((m0 != m1).sum()),
                           state="MEASURED" if supported[pat] else "INSUFFICIENT_SPATIAL_SUPPORT")
                if supported[pat]:
                    row["models"] = {}
                    for mode, n in (("offset", 1), ("plane", 3)):
                        difference = fit(before[science], m0, n) - fit(at_science[science], m1, n)
                        fixed = fit(before[science], m1, n) - fit(at_science[science], m1, n)
                        row["models"][mode] = {
                            label: operations["metric"](np, shift, flux, gram, energy, sensitivity)
                            for label, shift in (("adaptive", difference), ("fixed", fixed))
                        }
                if height == science_peak:
                    assert row["state"] == "MEASURED" and row["missed"] == previous_row["contaminatedAfterKept"]
                    assert row["excluded"] == 192 - previous_row["afterKept"]
                    for mode in row["models"]:
                        assert row["models"][mode]["adaptive"] == previous_row["models"][mode]["dynamic"]
                        assert row["models"][mode]["fixed"] == previous_row["models"][mode]["fixedAfter"]
                rows.append(row)

    summary = {}
    for height in p["auxiliaryPeaksADU"]:
        experiment = [row for row in rows if row["auxiliaryPeakADU"] == height]
        by_profile = {}
        for name in ctx["templates"]:
            selected = [row for row in experiment if row["profile"] == name]
            assert len(selected) == 72
            scored = [r for r in selected if "models" in r]
            by_profile[name] = dict(detectAny=sum(r["missed"] < r["contaminated"] for r in selected),
                completeExclusion=sum(r["missed"] == 0 for r in selected),
                medExcluded=float(np.median([r["excluded"] for r in selected])),
                states=dict(Counter(r["state"] for r in selected)),
                passCounts={f"{m}:{a}": sum(r["models"][m][a]["passed"] for r in scored)
                            for m in ("offset", "plane") for a in ("adaptive", "fixed")})
        summary[str(height)] = by_profile
    assert len(rows) == 504 * len(p["auxiliaryPeaksADU"])
    result = dict(schema=p["schema"], protocolSha256=sha256(pp.read_bytes()).hexdigest(),
                  baselineTrialsReplayed=504, summary=summary, trials=rows,
                  nativeExecutions=0, scientificClosures=0, independentFields=1)
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
