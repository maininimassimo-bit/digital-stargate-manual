"""Screen a rigid ACS throughput displacement against area-corrected data."""
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

from astropy.coordinates import get_body_barycentric_posvel, SkyCoord
from astropy.io import fits
from astropy.time import Time
from astropy import units as u
from astropy.wcs import WCS
import numpy as np


ROOT = Path(__file__).resolve().parent
DISK = Path("O:/")
SOURCE = Path("U:/coordinatore-r4-bkl046/BKL046-N11B-ACS-PSF-DQ-20261203")
PROTOCOL_PIN = "48c35ac1f6b46ed7c5e3f5630c3364aeff6f5b9d4522ecc3aa38d8a14f9d5e3c"
CURVES = {"f658n": "3861370f71db2e6e16ba1dd26454fdadde362dea1c41081d1729fb05085db110",
          "f660n": "aa6145d43e46a4fe3f404569170af7b8a0a61628ba79d5d88808ecd149915980"}
LINES = np.array([6549.86, 6564.614, 6585.27])
C = 299792.458


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Frozen source differs: {path.name}")
    return raw


def geometry():
    manifest = json.loads(pinned(SOURCE / "acquisizione.json",
                                 "a66a8e470d4a771faba4e5306c8c684994f6de2435550fe37e4d418618469bfd"))
    sky = SkyCoord(74.2, -66.405, unit="deg")
    direction = sky.cartesian.xyz.value
    records = {}
    for row in manifest["products"]:
        if row["band"] not in CURVES:
            continue
        path = SOURCE / "flc" / row["name"]
        with path.open("rb") as stream:
            if file_digest(stream, "sha256").hexdigest() != row["sha256"] or path.stat().st_size != row["byteLength"]:
                raise ValueError(f"ACS FITS source differs: {path.name}")
        with fits.open(path, memmap=True, do_not_scale_image_data=True) as hdus:
            header = hdus[0].header
            detector = []
            if header["FILTER1"].lower() != row["band"] and header["FILTER2"].lower() != row["band"]:
                raise ValueError("Unexpected filter identity")
            for index in (1, 2):
                science = hdus["SCI", index].header
                x, y = map(float, WCS(science, hdus).celestial.world_to_pixel(sky))
                if 0 <= x < science["NAXIS1"] and 0 <= y < science["NAXIS2"]:
                    detector.append((index, science, x, y))
            if len(detector) != 1:
                raise ValueError("Science center is not uniquely bound to a chip")
            index, science, x, y = detector[0]
            mid = (header["EXPSTART"] + header["EXPEND"])/2
            _, velocity = get_body_barycentric_posvel("earth", Time(mid, format="mjd", scale="utc"))
            projection = float(velocity.xyz.to_value(u.km/u.s) @ direction)
            duration = int(header["EXPTIME"])
            key = row["band"], row["visit"], duration
            if key in records:
                raise ValueError("Exposure identity is not unique")
            records[key] = {"exposure": row["name"], "sha256": row["sha256"], "band": row["band"],
                            "visit": row["visit"], "seconds": duration, "midUtcMjd": mid,
                            "chip": science["CCDCHIP"], "scienceExtver": index,
                            "scienceCenterPixelXYZeroBased": [x, y], "earthTowardTargetKmS": projection,
                            "primaryHeader": {field: header.get(field) for field in
                                              ("APERTURE", "PFLTFILE", "DFLTFILE", "DARKFILE")},
                            "scienceHeader": {field: science.get(field) for field in
                                              ("PHOTFLAM", "PHOTPLAM", "PHOTBW", "VAFACTOR")}}
    if set(records) != {(band, visit, t) for band in CURVES for visit in ("01", "02") for t in (348, 465)}:
        raise ValueError("Incomplete visit and exposure matrix")
    return records


def passband(band):
    path = DISK / "BKL046-N11B-HST-copertura-continuo-20261203" / f"{band.upper()}.vot"
    xml = ET.fromstring(pinned(path, CURVES[band]))
    wave, throughput = np.array([[float(cell.text) for cell in row] for row in xml.findall(".//{*}TR")]).T
    if not np.all(np.diff(wave) > 0) or not np.isfinite(throughput).all() or np.any(throughput < 0):
        raise ValueError("Invalid throughput profile")
    return wave, throughput


def synthesize(wave, throughput, displacement, radial_velocity, strength, intrinsic_sigma):
    # Evaluate a positive displacement as a redward shift of the throughput curve.
    knots = wave + displacement
    response = knots * throughput
    norm = np.trapezoid(response, knots)
    widths = np.linspace(-5, 5, 81)
    weights = np.exp(-0.5 * widths**2)
    weights /= weights.sum()
    wavelengths = LINES[:, None] * (1 + (radial_velocity + intrinsic_sigma * widths)/C)
    return float((np.interp(wavelengths, knots, response/norm, left=0, right=0) @ weights) @ strength)


def bounds(values):
    return [float(np.min(values)), float(np.max(values))]


def main(output):
    pinned(ROOT / "PROTOCOLLO.md", PROTOCOL_PIN)
    optical = ROOT.parent / "BKL046-N11B-WiFeS-Passabande-20261209/riscontro.json"
    optics = json.loads(pinned(optical, "e0a40d5439fd99afcf0bd51a42513c5ecf4b1ab6b83a6628fac49b8874b5f212"))
    velocity = optics["publishedHaVelocityKmS"][0]
    dispersion = optics["publishedHaDispersionKmS"][0]
    ratios = optics["publishedNii6584OverHa"]
    strength = np.array([0.32567*ratios, 1, ratios])
    observations = geometry()
    src = DISK / "BKL046-N11B-FLC-PAM-diffuso-stelle-20261203/riscontro-diffuso.json"
    corrected = json.loads(pinned(src, "0a1812666ca376f36be1fe105951ee7451357cdc6df27ec91a100b6c39214254"))
    data = {}
    for band in CURVES:
        observed = np.array([row["correctedRatios"][band] for row in corrected["grid"] if not row["isMainScienceCenter"]])
        if len(observed) != 87:
            raise ValueError("Unexpected corrected data support")
        observed_center, = [row["correctedRatios"][band] for row in corrected["grid"] if row["isMainScienceCenter"]]
        wave, throughput = passband(band)
        thresholds = [float(observed.min()), float(np.median(observed)), float(observed.max())]
        rows = []
        for duration in (348, 465):
            systemic = [velocity - observations[band, visit, duration]["earthTowardTargetKmS"] for visit in ("01", "02")]

            def signal(shift, v):
                return synthesize(wave, throughput, shift, v, strength, dispersion)

            ranges = []
            for radius in (0, 6.5):
                scenarios = [np.array([signal(shift, v + dv) for shift in np.linspace(-radius, radius, 27)
                                       for dv in np.linspace(-8, 8, 17)]) for v in systemic]
                ranges.append([float(scenarios[1].min()/scenarios[0].max()),
                               float(scenarios[1].max()/scenarios[0].min())])
            shifts = np.linspace(-50, 50, 1001)
            reference = signal(0, systemic[0])
            scan = np.array([signal(s, systemic[1])/reference for s in shifts])
            near = {}
            for label, threshold in zip(("minimum", "median", "maximum"), thresholds, strict=True):
                available = shifts[scan >= threshold]
                near[label] = float(available[np.argmin(np.abs(available))]) if len(available) else None
            rows.append({"seconds": duration, "earthCorrectedVelocityKmS": systemic,
                         "zeroDisplacementWithHstOrbitRatioRange": ranges[0],
                         "independentDisplacements6p5AngstromRatioRange": ranges[1],
                         "scanVisit02OnlyRatioRange": bounds(scan),
                         "nearestVisit02OnlyDisplacementToExceedObservedAngstrom": near})
        data[band] = {"observedMinMedianMax": thresholds, "observedScienceCenterRatio": observed_center,
                      "sensitivity": rows}
    report = {"protocol": "BKL046_N11B_ACS_BANDPASS_RIGID_SHIFT_SENSITIVITY_V1",
              "protocolSha256": PROTOCOL_PIN, "records": list(observations.values()), "bands": data,
              "earthEphemeris": "astropy builtin", "hstProjectedOrbitalSensitivityKmS": [-8, 8],
              "fieldDependentPassbandMeasured": False, "localEmissionMixtureMeasured": False,
              "nativeExecutions": 0, "scientificClosure": False}
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
