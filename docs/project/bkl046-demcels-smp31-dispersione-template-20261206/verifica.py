"""Separate template-to-template dispersion from the shared residual against the SMP31 proxy."""
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import sys

import numpy as np


ROOT = Path(__file__).parent.parent / "BKL046-DeMCELS-SMP31-recupero-reale-controllo-590s-20261206"
SCRIPT_PIN = "619e86929c7d6b487ecbb646e101954207f4de3ed7b55790a677ec71adc3bd9c"
REPORT_PIN = "d3770944b4311f9144d6de31fbc603e53f7bfb417aadad129ee73ea9a724c1a7"
MARKER = '            cases.append({"long":name,"independent30SecondTemplate":short,'


def checked(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"{path.name}: fingerprint differs")
    return value


def decompose(weights, reconstructed, reference, names):
    errors = reconstructed - reference
    mean_error = errors.mean(axis=0)
    total = float(np.mean((errors**2) @ weights))
    common = float(weights @ mean_error**2)
    spread = float(np.mean(((errors-mean_error)**2) @ weights))
    ref_energy = float(weights @ reference**2)
    ref_flux = float(weights @ reference)
    assert total > 0 and min(ref_energy, ref_flux) > 0
    assert abs(total-common-spread) <= 1e-12*total

    signed_per_pixel = np.sign(errors)
    agreement = np.all(signed_per_pixel > 0, axis=0) | np.all(signed_per_pixel < 0, axis=0)
    pairs = []
    for i, j in combinations(range(len(names)), 2):
        change = reconstructed[i]-reconstructed[j]
        pairs.append(dict(
            templates=[names[i], names[j]],
            fractionalSignedFluxDifference=float(weights @ change) / ref_flux,
            fractionalAbsolutePixelDifference=float(weights @ np.abs(change)) / ref_flux,
            rmsDifferenceRelativeToReference=float(np.sqrt((weights @ change**2) / ref_energy)),
        ))
    if pairs:
        mean_pair_energy = float(np.mean([p["rmsDifferenceRelativeToReference"]**2 * ref_energy for p in pairs]))
        expected = 2*len(names)*spread/(len(names)-1)
        assert abs(mean_pair_energy-expected) <= 1e-12*total

    return dict(
        commonShareOfSquaredResidual=common/total,
        templateDispersionShareOfSquaredResidual=spread/total,
        commonRmsRelativeToReference=float(np.sqrt(common/ref_energy)),
        templateRmsRelativeToReference=float(np.sqrt(spread/ref_energy)),
        absoluteMeanResidualRelativeToReferenceFlux=float(weights @ np.abs(mean_error))/ref_flux,
        meanOfAbsoluteResidualRelativeToReferenceFlux=float(np.mean(np.abs(errors) @ weights))/ref_flux,
        apertureAreaFractionWithSameResidualSign=float(weights[agreement].sum()/weights.sum()),
        referenceEnergyFractionWithSameResidualSign=float(weights[agreement] @ reference[agreement]**2)/ref_energy,
        pairs=pairs,
    )


def run():
    code = ROOT / "verifica.py"
    source = checked(code, SCRIPT_PIN).decode("utf-8")
    oracle = json.loads(checked(ROOT / "riscontro.json", REPORT_PIN))
    assert source.count(MARKER) == 1
    hook = '            observe(name, short, target["weights"], restored["intensity"], proxy_value, support)\n'
    archive = {}

    def observe(long, short, weights, restored, proxy, support):
        group = archive.setdefault(long, {"weights": weights, "proxy": proxy, "images": {}})
        assert np.array_equal(group["weights"], weights) and np.array_equal(group["proxy"], proxy)
        assert short not in group["images"]
        group["images"][short] = restored, support

    context = {"__name__": "pinned_code", "__file__": str(code), "observe": observe}
    exec(compile(source.replace(MARKER, hook+MARKER), str(code), "exec"), context)
    current = context["run"]()
    previous = {(c["long"], c["independent30SecondTemplate"]): c["radii"] for c in oracle["cases"]}
    rerun = {(c["long"], c["independent30SecondTemplate"]): c["radii"] for c in current["cases"]}
    assert previous.keys() == rerun.keys()
    checks, report = 0, []
    for long, group in sorted(archive.items()):
        names = sorted(group["images"])
        proxy = group["proxy"]
        all_support = np.logical_and.reduce([group["images"][n][1] for n in names])
        results = []
        for i, radius in enumerate((1.5, 2.5, 3.5)):
            weights = group["weights"][i]
            keep = (weights > 0) & all_support
            coverage = float(weights[keep].sum()/weights.sum())
            assert coverage >= .995
            w, ref = weights[keep], proxy[keep]
            arrays = np.stack([group["images"][n][0][keep] for n in names])
            for n, data in zip(names, arrays, strict=True):
                expected = previous[(long,n)][i]["filled"]["fractionalDifference"]
                repeated = rerun[(long,n)][i]["filled"]["fractionalDifference"]
                actual = float(w @ data) / float(w @ ref) - 1
                assert abs(actual-expected) < 1e-12 and abs(actual-repeated) < 1e-12
                checks += 1
            if len(names) >= 2:
                stats = decompose(w, arrays, ref, names)
                results.append(dict(radiusArcsec=radius, supportFraction=coverage, **stats))
        report.append(dict(long=long, templates=names, radii=results,
                           dispersionEstimableFromAvailableTemplates=len(names) >= 2))
    assert len(report) == 8 and checks == 51
    eligible = [r for r in report if r["dispersionEstimableFromAvailableTemplates"]]
    assert len(eligible) == 7
    summary = {}
    for i, radius in enumerate((1.5, 2.5, 3.5)):
        rows = [r["radii"][i] for r in eligible]
        fraction = [r["commonShareOfSquaredResidual"] for r in rows]
        distances = [p["fractionalAbsolutePixelDifference"] for r in rows for p in r["pairs"]]
        assert len(distances) == 11
        summary[str(radius)] = dict(
            longFrames=len(rows), dependentPairs=len(distances),
            commonSquaredResidualShareRange=[min(fraction),max(fraction)],
            commonSquaredResidualShareMedian=float(np.median(fraction)),
            absolutePairwisePixelDifferenceRange=[min(distances),max(distances)],
            allTemplatesHaveCommonShareOverHalf=all(x > .5 for x in fraction),
        )
    return dict(schema="BKL046_SMP31_TEMPLATE_DISPERSION_SHARED_RESIDUAL_V1",
                evidenceSha256=REPORT_PIN, implementationSha256=SCRIPT_PIN,
                matchedApertureSums=checks, longReference=oracle["proxy"],
                identicalReferenceForAllTemplatesWithinLong=True,
                decompositionSeparatesPhysicalBiasFromNoise=False, variationIsNotAnUncertaintyInterval=True,
                sameExposureTruthAvailable=False, scientificClosure=False, summary=summary, cases=report)


if __name__ == "__main__":
    result = run()
    with Path(sys.argv[1]).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")

