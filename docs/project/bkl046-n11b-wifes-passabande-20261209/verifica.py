"""Compare the published WiFeS line mixture with the repeat-visit ACS excess."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

import numpy as np


SOURCE_PIN = "6887d9a669d86c0ce4ceee7688f7ddaefcb70bb24765fab407b7d52ffbf4959a"
FILTERS = {
    "F658N": "3861370f71db2e6e16ba1dd26454fdadde362dea1c41081d1729fb05085db110",
    "F660N": "aa6145d43e46a4fe3f404569170af7b8a0a61628ba79d5d88808ecd149915980",
}
C = 299792.458
WAVELENGTHS = np.array([6549.86, 6564.614, 6585.27])


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Input differs: {path.name}")
    return raw


def numeric_row(html, identifier, expected_size):
    match, = re.findall(rf'<tr id="{re.escape(identifier)}"[^>]*>(.*?)</tr>', html, re.DOTALL)
    cells = tuple(map(float, re.findall(r"<td[^>]*>([^<]+)</td>", match)))
    if len(cells) != expected_size or cells[:2] != (74.1983, -66.4058):
        raise ValueError("Unexpected WiFeS field")
    return cells


def response(archive, band):
    path = archive / "BKL046-N11B-HST-copertura-continuo-20261203" / f"{band}.vot"
    xml = ET.fromstring(pinned(path, FILTERS[band]))
    wave, throughput = np.array([[float(cell.text) for cell in row] for row in xml.findall(".//{*}TR")]).T
    weighted = wave * throughput
    if not np.all(np.diff(wave) > 0) or not np.isfinite(weighted).all() or np.any(weighted < 0):
        raise ValueError(f"Invalid filter {band}")
    return wave, weighted / np.trapezoid(weighted, wave)


def observed_ratios(archive):
    path = archive / "BKL046-N11B-F660N-scala-spaziale-20261203" / "riscontro.json"
    data = json.loads(pinned(path, "06acd30bf6c3add43db77f0099a5a98b7a8821a8fd18eb527792cdad06cde5cf"))
    rows = [row for row in data["rows"] if row["data"] and not row["isMainScienceCenter"]]
    deltas = np.array([[row["data"]["byVisit"][band.lower()]["02"] - row["data"]["byVisit"][band.lower()]["01"]
                        for band in FILTERS] for row in rows])
    if len(rows) != 87 or not np.all(deltas > 0):
        raise ValueError("Unexpected ACS excess support")
    return deltas[:, 1] / deltas[:, 0]


def main(source, archive):
    html = pinned(source, SOURCE_PIN).decode("utf-8")
    kinematics = numeric_row(html, "Sx3.T2.10.11", 8)
    fluxes = numeric_row(html, "Sx3.T4.8.10", 12)
    ha, ha_error, nii, nii_error = fluxes[6:10]
    if kinematics[2:4] != (ha, ha_error) or min(ha, ha_error, nii, nii_error) <= 0:
        raise ValueError("Unexpected cross-table line measures")
    velocity, velocity_error, sigma, sigma_error = kinematics[4:8]
    relative = nii / ha
    extremes = [(nii - 2*nii_error)/(ha + 2*ha_error), (nii + 2*nii_error)/(ha - 2*ha_error)]
    curves = [response(archive, band) for band in FILTERS]
    profile_u = np.linspace(-6, 6, 121)
    gaussian = np.exp(-0.5 * profile_u**2)
    gaussian /= gaussian.sum()

    def coefficients(v, width):
        wavelengths = WAVELENGTHS[:, None] * (1 + (v + width*profile_u)/C)
        return np.array([np.interp(wavelengths, wave, through, left=0, right=0) @ gaussian
                         for wave, through in curves])

    nominal = coefficients(velocity, sigma) @ [relative * 0.32567, 1, relative]
    samples = []
    pure_doublet = []
    for v in np.linspace(velocity - 35, velocity + 35, 141):
        for width in (0, sigma, 30):
            coeff = coefficients(v, width)
            for weak_fraction in (0.32, 0.35):
                pure = coeff @ [weak_fraction, 0, 1]
                pure_doublet.append(pure[1] / pure[0])
                for ratio in extremes:
                    mixed = coeff @ [ratio * weak_fraction, 1, ratio]
                    samples.append(mixed[1] / mixed[0])
    continuum = []
    for slope in range(-4, 5):
        signals = [np.trapezoid(through*(wave/WAVELENGTHS[1])**slope, wave)
                   for wave, through in curves]
        continuum.append(signals[1] / signals[0])
    obs = observed_ratios(archive)
    upper = float(max(*samples, *continuum))
    return {
        "protocol": "BKL046_N11B_WIFES_PUBLISHED_LINES_ACS_PASSBANDS_V1",
        "sourceSha256": SOURCE_PIN,
        "filterSha256": FILTERS,
        "publishedNii6584OverHa": relative,
        "sampledNii6584OverHaRange": extremes,
        "publishedHaVelocityKmS": [velocity, velocity_error],
        "publishedHaDispersionKmS": [sigma, sigma_error],
        "sampledVelocityHalfRangeKmS": 35,
        "sampledProfileDispersionKmS": [0, sigma, 30],
        "sampledWeakDoubletFractions": [0.32, 0.35],
        "nominalF660nOverF658n": float(nominal[1] / nominal[0]),
        "sampledLineMixtureRange": [float(min(samples)), float(max(samples))],
        "sampledPureDoubletRange": [float(min(pure_doublet)), float(max(pure_doublet))],
        "sampledContinuumRange": [float(min(continuum)), float(max(continuum))],
        "observedExcessRange": [float(obs.min()), float(obs.max())],
        "aperturesBelowSampledMixtureUpper": int((obs <= upper).sum()),
        "apertures": len(obs),
        "matchedApertureSpectra": False,
        "backgroundOriginEstablished": False,
        "scientificClosure": False,
        "nativeExecutions": 0,
    }


if __name__ == "__main__":
    print(json.dumps(main(*map(Path, sys.argv[1:])), indent=2, sort_keys=True, allow_nan=False))
