"""Measure dense inverse-basis sampling effects in the frozen nine Gaia spectra."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import sys
import types
from zipfile import ZipFile


PLAN_SHA = "8c4a6d176ba01c99ab7d66b84c2ec7e31afdfb9d17f97885e5238e67f417caad"
COHORT_SHA = "77886a9db548ee8c532c32037ed1ff26477623cec98459c767b585c96822ed8e"
HELPER_SHA = "9cedacef5e611eb1beb0188a2cd5ea4ceb77393ee18dc7a841914f0d18638a84"
WHEEL_SHA = "6a4b9fc7517bb2cadf1e875ed46aad7555a5e31e94052def9b76256bdfb0d2e5"


def checked(path, expected):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return data


def verify_package(wheel_path, install):
    with ZipFile(io.BytesIO(checked(wheel_path, WHEEL_SHA))) as wheel:
        nodes = [name for name in wheel.namelist()
                 if name.startswith("gaiaxpy/") and not name.endswith("/")]
        if not nodes or len(set(nodes)) != len(nodes):
            raise ValueError("Invalid wheel payload")
        for name in nodes:
            if wheel.read(name) != (install/name).read_bytes():
                raise ValueError(f"Installed file differs from wheel: {name}")
        package = install / "gaiaxpy"
        installed = {path.relative_to(install).as_posix() for path in package.rglob("*")
                     if path.is_file() and "__pycache__" not in path.parts}
        if installed != set(nodes):
            raise ValueError("Installed package has extra files")
    return len(nodes)


def offline(event, _):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.gethostbyname"}:
        raise RuntimeError("Unexpected network attempt")


def spectra(data, sampling=None):
    rows, wave = gaiaxpy.calibrate(data, sampling=sampling, release="dr3",
                                    with_correlation=False, save_file=False, disable_info=True)
    by_id = {str(int(row.source_id)): np.asarray(row.flux) for row in rows.itertuples(index=False)}
    if len(by_id) != 9 or not np.all(np.diff(wave) > 0):
        raise ValueError("Unexpected sample grid or cohort")
    if any(signal.shape != wave.shape or not np.isfinite(signal).all() for signal in by_id.values()):
        raise ValueError("Invalid flux vector")
    if sampling is not None:
        np.testing.assert_array_equal(wave, sampling)
    return wave, by_id


def project(wave, signal, center, width, photon):
    weights = photon(wave, center-width/2, center+width/2)
    result = float(weights @ signal)
    if not np.isfinite(result) or result <= 0:
        raise ValueError("Nonpositive flux")
    return result


def analyze(args, plan, helper):
    records = json.loads(checked(args.gaia / "riscontro-coefficienti.json", COHORT_SHA))["targets"]
    prior = json.loads(checked(args.prior, plan["historicalComparisonSha256"]))
    by_id = {r["sourceId"]: r for r in prior["targets"]}
    if ({r["sourceId"] for r in records} != by_id.keys() or len(records) != 9):
        raise ValueError("Frozen cohort differs")
    inputs = []
    for row in records:
        source = row["sourceId"]
        if row["target"] != by_id[source]["target"]:
            raise ValueError("Source association differs")
        inputs.append(pd.read_csv(io.BytesIO(checked(args.gaia / row["csv"], row["csvSha256"]))))
    data = pd.concat(inputs, ignore_index=True)
    standard, source_default = spectra(data)
    if standard.size != 343:
        raise ValueError("Unexpected default grid")
    # Cross-check the DataFrame reader against the original per-source CSV entry point.
    for record in records:
        frame, wave = gaiaxpy.calibrate(args.gaia / record["csv"], release="dr3",
                                        with_correlation=False, save_file=False, disable_info=True)
        if frame.shape[0] != 1 or str(int(frame.iloc[0]["source_id"])) != record["sourceId"]:
            raise ValueError("Unexpected CSV source")
        np.testing.assert_array_equal(wave, standard)
        np.testing.assert_allclose(frame.iloc[0]["flux"], source_default[record["sourceId"]],
                                   rtol=2e-13, atol=0)
    _, source_custom = spectra(data, standard.copy())
    grid_spec = plan["denseGrids"]
    dense = {}
    for step in grid_spec["stepsNm"]:
        low, high = grid_spec["startNm"], grid_spec["stopNm"]
        n = round((high-low)/step) + 1
        dense[step] = spectra(data, np.linspace(low, high, n))
    coarse_step, fine_step = grid_spec["stepsNm"]
    results = []
    overlap = (standard >= grid_spec["startNm"]) & (standard <= grid_spec["stopNm"])
    for source, target in by_id.items():
        default = source_default[source]
        custom = source_custom[source]
        scale = np.linalg.norm(default[overlap])
        same_grid = float(np.linalg.norm(custom[overlap] - default[overlap])/scale)
        dense_at_nodes = np.interp(standard[overlap], dense[fine_step][0], dense[fine_step][1][source])
        np.testing.assert_allclose(dense_at_nodes, custom[overlap], rtol=2e-10, atol=0)
        bands = {}
        for band in target["bands"]:
            center, width = band["centerNm"], band["widthNm"]
            original = project(standard, default, center, width, helper)
            rerun = project(standard, custom, center, width, helper)
            estimates = [project(wave, bysource[source], center, width, helper)
                         for wave, bysource in (dense[coarse_step], dense[fine_step])]
            bands[center,width] = dict(
                centerNm=center, widthNm=width,
                customSameGridDelta=rerun/original-1, denseGridDelta=estimates[1]/original-1,
                denseConvergenceDelta=estimates[0]/estimates[1]-1,
                revisedResidual=(1+band["gaiaRelativeToNgsl"])*estimates[1]/original-1,
            )
        colors = []
        for ratio in target["colors"]:
            center, width = ratio["numeratorCenterNm"], ratio["widthNm"]
            blue, red = bands[center,width], bands[ratio["denominatorCenterNm"],width]
            factor = (1+blue["denseGridDelta"])/(1+red["denseGridDelta"])
            colors.append(dict(numeratorCenterNm=center, widthNm=width,
                               denseGridDelta=factor-1, priorResidual=ratio["colorResidual"],
                               revisedResidual=(1+ratio["colorResidual"])*factor-1))
        results.append(dict(sourceId=source, target=target["target"], sameGridRelativeL2=same_grid,
                            bands=list(bands.values()), colors=colors))

    summary = []
    for center, width in ((500.7, 3), (500.7, 9), (672.4, 3), (672.4, 9)):
        rows = [c for result in results for c in result["colors"]
                if (center,width) == (c["numeratorCenterNm"], c["widthNm"])]
        summary.append(dict(
            numeratorCenterNm=center, widthNm=width,
            maxAbsoluteDenseGridDelta=max(abs(c["denseGridDelta"]) for c in rows),
            priorMedianAbsoluteResidual=float(np.median([abs(c["priorResidual"]) for c in rows])),
            revisedMedianAbsoluteResidual=float(np.median([abs(c["revisedResidual"]) for c in rows])),
            revisedMaxAbsoluteResidual=max(abs(c["revisedResidual"]) for c in rows),
        ))
    return dict(schema=plan["schema"], planSha256=PLAN_SHA, sourceCount=len(results),
                csvEntryPointCrossChecks=len(records), sameGridMaxRelativeL2=max(r["sameGridRelativeL2"] for r in results),
                maxAbsDenseConvergenceDelta=max(abs(b["denseConvergenceDelta"]) for r in results for b in r["bands"]),
                colorSummary=summary, targets=results, forwardInstrumentSimulated=False,
                effectiveGaiaResolutionIncreased=False, scientificClosures=0, pixInsightExecutions=0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for arg in ("site", "gaia", "prior", "photon-helper", "wheel"):
        parser.add_argument("--" + arg, type=Path, required=True)
    args = parser.parse_args()
    plan = json.loads(checked(Path(__file__).with_name("protocollo.json"), PLAN_SHA))
    wheel_count = verify_package(args.wheel, args.site)
    sys.path.insert(0, str(args.site.resolve()))
    sys.addaudithook(offline)
    import gaiaxpy
    import numpy as np
    import pandas as pd
    if gaiaxpy.__version__ != "2.2.0":
        raise ValueError("Unexpected GaiaXPy version")
    Path(gaiaxpy.__file__).resolve().relative_to(args.site.resolve())
    helper = types.ModuleType("frozen_photon_helper")
    exec(compile(checked(args.photon_helper, HELPER_SHA), str(args.photon_helper), "exec"), helper.__dict__)
    helper.np = np
    report = analyze(args, plan, helper.photon_weights)
    report["packageFilesVerified"] = wheel_count
    report["wheelSha256"] = WHEEL_SHA
    print(json.dumps(report, indent=2, allow_nan=False))