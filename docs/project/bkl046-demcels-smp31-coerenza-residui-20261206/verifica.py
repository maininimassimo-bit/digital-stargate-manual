"""Compare repeatable residual positions across the eight long SMP31 observations."""
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import sys

from astropy import units as u
import numpy as np


ROOT = Path(__file__).parent.parent
NATIVE = ROOT / "BKL046-DeMCELS-SMP31-recupero-reale-controllo-590s-20261206"
DISPERSION = ROOT / "BKL046-DeMCELS-SMP31-dispersione-template-20261206"
CODE_SHA = "619e86929c7d6b487ecbb646e101954207f4de3ed7b55790a677ec71adc3bd9c"
NATIVE_SHA = "d3770944b4311f9144d6de31fbc603e53f7bfb417aadad129ee73ea9a724c1a7"
DISPERSION_SHA = "65bec7e46900d68f2c162e9572f9383c4ee706f37e6c46678c64b6cf3c339af9"
MARKER = '            cases.append({"long":name,"independent30SecondTemplate":short,'
HOOK = """            observe(name, short, target, restored["intensity"], proxy_value, support,
                    cp, common_var, east, north, c, wing["broaden"],
                    g["kernel"], mask["project_template"], mask["SOURCE"])
"""


def pinned(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"{path.name}: fingerprint differs")
    return data


def comparison(ensemble, all_support, grid, exposures, subtract_radial):
    outputs = {}
    radial_bins = np.digitize(grid["r"], [1.5, 2.5], right=True)
    for radius, weights in zip((1.5, 2.5, 3.5), grid["weights"], strict=True):
        select = (weights > 0) & all_support
        w = weights[select]
        coverage = float(w.sum()/weights.sum())
        assert coverage >= .995
        data = ensemble[:,select].copy()
        if subtract_radial:
            for label in np.unique(radial_bins[select]):
                zone = radial_bins[select] == label
                average = (data[:,zone] @ w[zone])/w[zone].sum()
                data[:,zone] -= average[:,None]
        weighted = data * np.sqrt(w)
        norms = np.linalg.norm(weighted,axis=1)
        assert np.all(norms > 0)
        normalized = weighted / norms[:,None]
        gram = normalized @ normalized.T
        pairs = [{"exposures":[exposures[i],exposures[j]],"cosine":float(gram[i,j])}
                 for i,j in combinations(range(len(exposures)),2)]
        values = [p["cosine"] for p in pairs]
        nonzero = np.sign(data)
        agreeing = (np.all(nonzero > 0,axis=0) | np.all(nonzero < 0,axis=0))
        common_raw_share = float(np.linalg.norm(weighted.mean(axis=0))**2 / np.mean(norms**2))
        outputs[str(radius)] = dict(
            coverage=coverage, pairCount=len(pairs), positiveCosines=sum(value > 0 for value in values),
            cosineRange=[min(values),max(values)], medianCosine=float(np.median(values)),
            equalPoseWeightCommonSquaredResidualShare=common_raw_share,
            apertureAreaFractionWithSameSignAcrossPoses=float(w[agreeing].sum()/w.sum()),
            pairs=pairs,
        )
    return outputs


def run():
    code = NATIVE / "verifica.py"
    source = pinned(code, CODE_SHA).decode("utf-8")
    oracle = json.loads(pinned(NATIVE / "riscontro.json", NATIVE_SHA))
    dispersion = json.loads(pinned(DISPERSION / "riscontro.json", DISPERSION_SHA))
    assert dispersion["evidenceSha256"] == NATIVE_SHA and dispersion["matchedApertureSums"] == 51
    assert source.count(MARKER) == 1
    common_var_all = max(p["fwhmArcsec"]**2/(8*np.log(2)) for p in oracle["proxyCalibrations"]) + .015
    archive = {}
    historical = {(c["long"], c["independent30SecondTemplate"]): c["radii"] for c in oracle["cases"]}

    def observe(long, short, target, restored, proxy, support, cp, variance, east, north,
                grid, broaden, kernel, project, point):
        assert cp > 0 and common_var_all > variance
        for w, row in zip(target["weights"], historical[(long, short)], strict=True):
            selected = (w > 0) & support
            comparison_flux = float(w[selected] @ proxy[selected])
            integrated = float(w[selected] @ restored[selected])/comparison_flux-1
            assert abs(integrated - row["filled"]["fractionalDifference"]) < 1e-12
        rest = (restored - proxy) / cp
        covariance = (common_var_all-variance)*np.eye(2)
        filtered, _ = broaden(target | {"intensity": rest, "valid": support}, covariance, kernel, point)

        # The original comparison samples the reference at target sky minus the
        # fitted reference-to-target displacement. Apply the inverse to project
        # the residual back onto the fixed reference grid.
        sky = grid["sky"].spherical_offsets_by(east*u.arcsec, north*u.arcsec)
        values, eligible = project(grid | {"sky": sky}, filtered)
        group = archive.setdefault(long, {})
        assert short not in group
        group[short] = values, eligible, grid

    context = {"__name__":"pinned_code","__file__":str(code),"observe":observe}
    exec(compile(source.replace(MARKER, HOOK+MARKER), str(code), "exec"), context)
    current = context["run"]()
    assert len(current["cases"]) == sum(map(len,archive.values())) == 17
    assert len(archive) == 8
    groups = sorted(archive)
    expected = {r["long"]: set(r["templates"]) for r in dispersion["cases"]}
    assert archive.keys() == expected.keys() and all(archive[k].keys() == expected[k] for k in archive)
    grid = next(iter(archive[groups[0]].values()))[2]
    all_support = grid["valid"].copy()
    ensemble = []
    for long in groups:
        rows = list(archive[long].values())
        for _, eligible, _ in rows:
            all_support &= eligible
        ensemble.append(np.mean([row[0] for row in rows],axis=0))
    ensemble = np.stack(ensemble)
    raw = comparison(ensemble, all_support, grid, groups, False)
    azimuthal = comparison(ensemble, all_support, grid, groups, True)
    return dict(schema="BKL046_SMP31_SHARED_RESIDUAL_SKY_COHERENCE_V1",
                evidenceSha256=NATIVE_SHA, dispersionReportSha256=DISPERSION_SHA,
                restoredApertureSumsVerified=51, longFrames=8, comparableRestorations=17,
                commonCircularFwhmArcsec=float(np.sqrt(8*np.log(2)*common_var_all)),
                gridExposure=oracle["proxy"], oneReferenceUsedForAllResiduals=True,
                usesStellarReferenceShiftToTarget=True, usesNebularFit=False,
                subtractsSeparateMeanInEachOfThreeRadialBinsForAzimuthalComparison=True,
                correlationIndependenceAssumed=False, causalPatternLocalizationEstablished=False,
                scientificClosure=False, rawResidual=raw, afterRemovingRadialMeans=azimuthal)


if __name__ == "__main__":
    result = run()
    with Path(sys.argv[1]).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")

