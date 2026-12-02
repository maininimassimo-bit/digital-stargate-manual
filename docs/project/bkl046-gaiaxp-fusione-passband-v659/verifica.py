"""Project the two Gaia XP bands separately and bound unknown cross-covariance."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
import zipfile


PINS = {
    "Source-ESA-XP_CONTINUOUS-4458990005388621952-v1.zip":
        "a8851494610614b3fbb5606b2f6795186331466834a2cdc1f0b12fb51b961a03",
    "Source-GaiaXPy-real-XpFilter_v375wiv142r.xml":
        "3dc0f2c73852eaa3082e21f21451a96bb20572fb4da9df4ffe721b0b2459ac88",
    "Studio-GaiaXPy-campionamento-reale-v1.json":
        "3e33a8ee033e08811e6ea0f49686ea27fb939df68cc417eedc7b52253a7e1f28",
    "Matrici-GaiaXPy-campionamento-reale-v1.npz":
        "8c169c67b5220423de33c46475568d6942e3cc2d9a0e56669bf9fd7ecd11637f",
}


def archived_inputs(folder):
    for name, pin in PINS.items():
        data = (folder / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != pin:
            raise ValueError(f"Pin differs: {name}")
        yield data


def source_row(source):
    with zipfile.ZipFile(io.BytesIO(source)) as archive:
        candidates = [n for n in archive.namelist() if n.lower().endswith((".xml", ".vot"))]
        name, = candidates
        root = ET.fromstring(archive.read(name))
    table, = root.findall(".//{*}TABLE")
    row, = table.findall(".//{*}TR")
    keys = [field.attrib["name"] for field in table.findall("{*}FIELD")]
    values = [cell.text for cell in row.findall("{*}TD")]
    return dict(zip(keys, values, strict=True))


def numbers(root, path):
    return np.asarray([float(node.text) for node in root.find(path)])


def band_projection(root, row, name):
    sz = int(row[f"{name}_n_parameters"])
    sigma = np.fromstring(row[f"{name}_coefficient_errors"], sep=" ")
    coeff = np.fromstring(row[f"{name}_coefficients"], sep=" ")
    packed = np.fromstring(row[f"{name}_coefficient_correlations"], sep=" ")
    if sz != 55 or sigma.size != sz or coeff.size != sz or packed.size != sz * (sz - 1) // 2:
        raise ValueError(f"Invalid coefficient geometry for {name}")
    j, i = np.tril_indices(sz, k=-1)
    covariance = np.eye(sz)
    covariance[i, j] = covariance[j, i] = packed
    covariance *= np.outer(sigma, sigma)
    model = numbers(root, f"XpSampling/{name}SampledBases").reshape(343, sz)
    merge = numbers(root, f"XpMerge/{name}Weights")
    return model * merge[:, None], covariance, coeff


def photon_weights(grid, lo, hi):
    """Integrate wavelength times each linear interpolation basis on a clipped interval."""
    weights = np.zeros_like(grid)
    for k, (x0, x1) in enumerate(zip(grid[:-1], grid[1:], strict=True)):
        width = x1 - x0
        a, b = max(0, lo - x0), min(width, hi - x0)
        if b <= a:
            continue
        integral = (b-a) * (x0 + (a+b)/2)
        right = (b-a) * (x0 * (a+b)/2 + (a*a+a*b+b*b)/3) / width
        weights[k] += integral - right
        weights[k+1] += right
    np.testing.assert_allclose(weights.sum(), (hi-lo) * (hi+lo)/2, rtol=1e-14)
    return weights


def analyze(folder):
    xml_source, model_source, report_source, matrix_source = archived_inputs(folder)
    row = source_row(xml_source)
    model = ET.fromstring(model_source)
    grid = numbers(model, "XpMerge/sampleMeanWavelengths")
    bp, rp = (band_projection(model, row, name) for name in ("bp", "rp"))
    formal = sum(design @ cov @ design.T for design, cov, _ in (bp, rp))
    flux = sum(design @ coeff for design, _, coeff in (bp, rp))
    with np.load(io.BytesIO(matrix_source), allow_pickle=False) as archive:
        np.testing.assert_array_equal(grid, archive["gridNm"])
        expected = archive["conditionalCovariance"]
        rel = float(np.linalg.norm(formal - expected) / np.linalg.norm(expected))
        if rel > 2e-13:
            raise ValueError(f"Conditional covariance replay differs: {rel}")
        np.testing.assert_allclose(flux, archive["predictedFlux"], rtol=2e-13, atol=0)
    cases = []
    for case in json.loads(report_source)["hypotheticalBandDiagnostics"]:
        center, width = case["centerNm"], case["widthNm"]
        w = photon_weights(grid, center - width/2, center + width/2)
        projections = [w @ design for design, _, _ in (bp, rp)]
        pieces = [float(p @ cov @ p) for p, (_, cov, _) in zip(projections, (bp, rp), strict=True)]
        if min(pieces) < 0:
            raise ValueError("Negative within-band variance")
        total = sum(pieces)
        np.testing.assert_allclose(total, case["conditionalFormalVariance"], rtol=2e-13)
        np.testing.assert_allclose(w @ flux, case["integral"], rtol=2e-13)
        sig_bp, sig_rp = np.sqrt(pieces)
        conditional = np.sqrt(total)
        cases.append({
            "centerNm": center, "widthNm": width, "bpVarianceFraction": pieces[0]/total,
            "rpVarianceFraction": pieces[1]/total,
            "conditionalFormalSigma": float(conditional),
            "crossCovarianceUnknownSigmaLowerRatio": float(abs(sig_bp-sig_rp)/conditional),
            "crossCovarianceUnknownSigmaUpperRatio": float((sig_bp+sig_rp)/conditional),
        })
    def bounds_for(weights):
        variances = []
        for design, cov, _ in (bp, rp):
            coeff_weights = weights @ design
            variances.append(float(coeff_weights @ cov @ coeff_weights))
        if min(variances) <= 0:
            raise ValueError("Mixed control has an unsupported variance")
        bp_sigma, rp_sigma = np.sqrt(variances)
        sigma = np.sqrt(sum(variances))
        return {
            "bpVarianceFraction": variances[0] / sum(variances),
            "conditionalFormalSigma": float(sigma),
            "crossCovarianceUnknownSigmaLowerRatio": float(abs(bp_sigma-rp_sigma)/sigma),
            "crossCovarianceUnknownSigmaUpperRatio": float((bp_sigma+rp_sigma)/sigma),
        }

    overlap = grid[np.any(bp[0] != 0, axis=1) & np.any(rp[0] != 0, axis=1)]
    center = float(np.median(overlap))
    control = photon_weights(grid, center - 4.5, center + 4.5)
    mixed = dict(centerNm=center, widthNm=9.0, overlapEndpointsNm=overlap[[0, -1]].tolist(),
                 **bounds_for(control))
    blue = photon_weights(grid, 500.7 - 4.5, 500.7 + 4.5)
    red = photon_weights(grid, 656.3 - 4.5, 656.3 + 4.5)
    # First-order derivative of log(B/R) around the archived flux vector.
    ratio_weights = blue / (blue @ flux) - red / (red @ flux)
    color = dict(blueCenterNm=500.7, redCenterNm=656.3, widthNm=9.0,
                 fluxRatio=float((blue @ flux) / (red @ flux)), **bounds_for(ratio_weights))
    return {
        "schema": "BKL046-GaiaXP-BP-RP-uncertainty-v659",
        "mixedControl": mixed, "firstOrderLogColorRatio": color,
        "inputs": PINS, "samples": len(grid), "sourceCount": 1,
        "relativeConditionalCovarianceReplayError": rel, "cases": cases,
        "crossCovarianceMeasured": False, "scientificClosures": 0, "pixInsightExecutions": 0,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", type=Path, required=True)
    parser.add_argument("--archive-directory", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.site.resolve()))
    import numpy as np
    if np.__version__ != "2.3.5":
        raise ValueError("Unexpected NumPy version")
    print(json.dumps(analyze(args.archive_directory), indent=2, allow_nan=False))