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


def main(folder, previous):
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
        return dict(load_visit(visit, prepared), gain=float(prepared[-1]), fwhm=visit["fwhmPix"])

    def rows(visit, entry, index, common_zp):
        scale = 10 ** ((common_zp - visit["zp"]) / 2.5)
        raw = native_rows(visit, entry, index, common_zp)
        active = np.unique(entry["rawIndices"][entry["tap"] > 0])
        yy, xx = np.divmod(active, visit["image"].shape[1])
        tx, ty = visit["truth"][index]
        px, py = np.rint([tx, ty]).astype(int)
        axis = live["axis"]
        phase = live["offsets"]
        extent = live["extent"]
        sigma = visit["fwhm"] / 2.354820045

        def integral(delta):
            return np.exp(-.5 * ((axis[:, None] + phase - delta) / sigma) ** 2).mean(axis=1)

        stamp = np.outer(integral(ty - py), integral(tx - px))
        stamp /= stamp.sum()
        gx, gy = xx - px + extent, yy - py + extent
        valid = (gx >= 0) & (gx < stamp.shape[1]) & (gy >= 0) & (gy < stamp.shape[0])
        gaussian = np.zeros(len(active))
        gaussian[valid] = stamp[gy[valid], gx[valid]]
        if len(active) != len(raw[1]) or not np.isclose(stamp.sum(), 1):
            raise ValueError("Gaussian support changed")
        return raw + (visit["gain"], scale, common_zp, index, gaussian)

    labels = [(pair_id, grid, mode, row)
              for pair_id, pair in enumerate(prior["pairs"])
              for grid in ("firstGrid", "secondGrid")
              for mode in ("equal", "inverseInputVariance")
              for row in pair["routes"][grid][mode]]
    label_iter = iter(labels)
    totals = {}
    mismatch = {}

    def compare(a, b, mode):
        pair_id, grid, expected_mode, baseline = next(label_iter)
        if expected_mode != mode or a[7:9] != b[7:9]:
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
            alternative_profile = np.concatenate((a[9], b[9]))
            rng = np.random.default_rng([SEED, pair_id, int(grid == "secondGrid"), a[8], mag_index, 1])
            photon_counts = rng.poisson(expected_flux * alternative_profile / per_electron,
                                        size=(DRAWS, len(alternative_profile)))
            measured_alternative = (photon_counts * per_electron) @ weight.T + fit
            bias = weight @ alternative_profile - 1
            residual = measured_alternative - expected_flux
            matched_measured = photon_error + fit + expected_flux
            coeff_source = src_variance / expected_flux
            for i, method in enumerate(("originalPixels", "stackGLS")):
                key = "/".join((str(pair_id), grid, mode, method, str(mag)))
                stats = mismatch.setdefault(key, dict(positions=0, draws=0, coveredGaussian=0,
                                                       coveredMatched=0, coveredGaussianBiasRemoved=0,
                                                       fractionalResponseBias=[]))
                width = THRESHOLD * np.sqrt(background[i]**2 +
                                            coeff_source[i] * np.maximum(measured_alternative[:, i], 0))
                matched_width = THRESHOLD * np.sqrt(background[i]**2 +
                                                    coeff_source[i] * np.maximum(matched_measured[:, i], 0))
                stats["positions"] += 1
                stats["draws"] += DRAWS
                stats["coveredGaussian"] += int(np.count_nonzero(abs(residual[:, i]) <= width))
                stats["coveredMatched"] += int(np.count_nonzero(total_error[:, i] <= matched_width))
                stats["coveredGaussianBiasRemoved"] += int(np.count_nonzero(
                    abs(residual[:, i] - expected_flux * bias[i]) <= width))
                stats["fractionalResponseBias"].append(float(bias[i]))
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
    prior_injections = json.loads(pinned(previous, "e77d2049d81a76755dca578fdf4f458eee46d2ce469e35e99114e7e419fde794"))
    if prior_injections["results"] != totals:
        raise ValueError("Matched injection baseline did not replay")
    for result in mismatch.values():
        bias = result.pop("fractionalResponseBias")
        result["medianFractionalResponseBias"] = float(np.median(bias))
        result["p90AbsoluteFractionalResponseBias"] = float(np.quantile(np.abs(bias), .9))
    return dict(schema="BKL046_ORION_POISSON_PSF_MISMATCH_V1", baselineReplayed=True,
                priorInjectionsSha256="e77d2049d81a76755dca578fdf4f458eee46d2ce469e35e99114e7e419fde794",
                positions=581, drawsPerPosition=DRAWS, magnitudes=MAGNITUDES,
                results=mismatch, nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1]), Path(sys.argv[2])), indent=2, sort_keys=True, allow_nan=False))