from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import runpy
import sys

CODE_SHA = "c687688c8bbf398da34451119b29a8a247d67018a9d2630042bf8025497e164f"
REPORT_SHA = "1f9d15c88fd0b2fdeab576438917b856cd2fa989a763978d03b7ab6b29ba3bc9"
MAGNITUDES = (16., 18.5, 20.5)
DRAWS = 16
SEED = 46072
THRESHOLD = 1.959963984540054


def pinned(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Unexpected digest for {path.name}")
    return data


def coeff(np, source, background):
    basis, singular, _ = np.linalg.svd(background, full_matrices=False)
    span = basis[:, singular > singular[0] * 1e-10]
    fit = source - span @ (span.T @ source)
    return fit / float(fit @ fit)


def operators(np, a, b, mode):
    ma, ya, pa, ba, sa = a[:5]
    mb, yb, pb, bb, sb = b[:5]
    pixels = np.concatenate((ya, yb))
    profile = np.concatenate((pa, pb))
    nuisance = np.zeros((len(pixels), 6))
    nuisance[:len(ya), :3] = ba
    nuisance[len(ya):, 3:] = bb
    sigma = np.repeat([sa, sb], [len(ya), len(yb)])
    original = coeff(np, profile / sigma, nuisance / sigma[:, None]) / sigma
    va, vb = (1., 1.) if mode == "equal" else (sa**-2, sb**-2)
    stack = np.hstack((va * ma, vb * mb)) / (va + vb)
    weighted = stack * sigma
    chol = np.linalg.cholesky(weighted @ weighted.T)
    design = np.linalg.solve(chol, stack @ np.column_stack((profile, nuisance)))
    stack_w = np.linalg.solve(chol.T, coeff(np, design[:, 0], design[:, 1:])) @ stack
    return pixels, profile, sigma, np.stack((original, stack_w))


def main(folder):
    source = folder / "orion.py"
    pinned(source, CODE_SHA)
    prior = json.loads(pinned(folder / "riscontro.json", REPORT_SHA))
    sys.argv[1:] = [str(folder)]
    globals_from_source = runpy.run_path(str(source))
    run = globals_from_source["run"]
    live = run.__globals__
    np = live["np"]
    load_visit = live["load_visit"]
    native_rows = live["native_rows"]
    stock = live["compare_same_model"]

    def load(visit, prepared):
        return dict(load_visit(visit, prepared), gain=float(prepared[-1]))

    def rows(visit, entry, index, common_zp):
        scale = 10 ** ((common_zp - visit["zp"]) / 2.5)
        return native_rows(visit, entry, index, common_zp) + (visit["gain"], scale, common_zp, index)

    labels = [(pair_id, grid, mode, row)
              for pair_id, pair in enumerate(prior["pairs"])
              for grid in ("firstGrid", "secondGrid")
              for mode in ("equal", "inverseInputVariance")
              for row in pair["routes"][grid][mode]]
    label_iter = iter(labels)
    totals = {}

    def compare(a, b, mode):
        pair_id, grid, expected_mode, baseline = next(label_iter)
        if expected_mode != mode or a[7:] != b[7:]:
            raise ValueError("Unexpected pair ordering")
        stock_result = stock(a[:5], b[:5], mode)
        if stock_result != baseline:
            raise ValueError("Original blank result did not replay")
        pixels, profile, sigma, weight = operators(np, a, b, mode)
        fit = weight @ pixels
        variance = (weight * sigma) ** 2
        background = np.sqrt(variance.sum(axis=1))
        want = np.array([[baseline[key + "Flux"], baseline[key + "Sigma"]]
                         for key in ("native", "stack")])
        if (not np.allclose(np.column_stack((fit, background)), want, atol=1e-6, rtol=1e-10)
                or not np.allclose(weight @ profile, 1, atol=1e-8, rtol=0)
                or np.min(profile) < 0):
            raise ValueError(f"Adjoint replay: fit={fit-want[:,0]}, sigma={background-want[:,1]}, response={weight@profile}, min={np.min(profile)}")
        per_electron = np.repeat([a[6] / a[5], b[6] / b[5]], [len(a[1]), len(b[1])])
        for mag_index, mag in enumerate(MAGNITUDES):
            expected_flux = 10 ** ((a[7] - mag) / 2.5)
            rng = np.random.default_rng([SEED, pair_id, int(grid == "secondGrid"), a[8], mag_index])
            src_variance = (weight ** 2) @ (expected_flux * profile * per_electron)
            injected = rng.poisson(expected_flux * profile / per_electron, size=(DRAWS, len(profile)))
            photon_error = (injected * per_electron - expected_flux * profile) @ weight.T
            total_error = abs(photon_error + fit)
            for i, method in enumerate(("originalPixels", "stackGLS")):
                key = "/".join((str(pair_id), grid, mode, method, str(mag)))
                counts = totals.setdefault(key, dict(positions=0, draws=0, coveredBackground=0,
                                                      coveredSource=0, sourceToBackgroundSigma=[]))
                counts["positions"] += 1
                counts["draws"] += DRAWS
                counts["coveredBackground"] += int(np.count_nonzero(total_error[:, i] <= THRESHOLD * background[i]))
                counts["coveredSource"] += int(np.count_nonzero(total_error[:, i] <=
                                               THRESHOLD * np.hypot(background[i], src_variance[i] ** .5)))
                counts["sourceToBackgroundSigma"].append(float(src_variance[i] ** .5 / background[i]))
        return stock_result

    live.update(load_visit=load, native_rows=rows, compare_same_model=compare)
    capture = StringIO()
    with redirect_stdout(capture):
        run()
    if next(label_iter, None) is not None or json.loads(capture.getvalue()) != prior:
        raise ValueError("Frozen experiment did not fully replay")
    for result in totals.values():
        ratios = result.pop("sourceToBackgroundSigma")
        result["medianSourceToBackgroundSigma"] = float(np.median(ratios))
    return dict(schema="BKL046_ORION_POINT_SOURCE_POISSON_GLS_V1", baselineSha256=REPORT_SHA,
                baselineCodeSha256=CODE_SHA, baselineReplayed=True, positions=581, drawsPerPosition=DRAWS,
                magnitudes=MAGNITUDES, rngSeed=SEED, results=totals, nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1])), indent=2, sort_keys=True, allow_nan=False))