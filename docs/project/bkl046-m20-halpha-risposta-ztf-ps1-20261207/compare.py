import argparse
from bisect import bisect_right
from hashlib import sha256
import json
from math import fsum, isclose, isfinite
from pathlib import Path
import xml.etree.ElementTree as ET

BASE = Path(__file__).resolve().parent
FILTERS = {
    "ZTF.r": ("Palomar/ZTF.r", "754e2be11327a57dc7c3b04b264fad2209b31e3e2e6fff9789f9459836c13380"),
    "PS1.r": ("PAN-STARRS/PS1.r", "7ad21faca8bfee5d7d9c82a1aac51c2b1bbdd0ce23e57e17d5abc539823b4b6c"),
}
LINES = {"NII6548": 6548.05, "Halpha": 6562.8, "NII6583": 6583.45,
         "SII6716": 6716.44, "SII6731": 6730.82}


def read_curve(label, profiles):
    filter_id, expected = FILTERS[label]
    raw = (profiles / (label + ".xml")).read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"{label}: VOTable hash mismatch")
    table = ET.fromstring(raw).find(".//{*}TABLE")
    fields = [(f.get("name"), f.get("unit") or None) for f in table.findall("{*}FIELD")]
    params = {p.get("name"): p.get("value") for p in table.findall("{*}PARAM")}
    if fields != [("Wavelength", "Angstrom"), ("Transmission", None)]:
        raise ValueError(f"{label}: unexpected fields {fields}")
    if params["filterID"] != filter_id or params["DetectorType"] != "1":
        raise ValueError(f"{label}: unexpected identifier or detector type")
    rows = [tuple(float(cell.text) for cell in row)
            for row in table.findall(".//{*}TABLEDATA/{*}TR")]
    wavelengths, response = map(tuple, zip(*rows, strict=True))
    if (len(rows) < 2 or not all(isfinite(x) and x > 0 for x in wavelengths)
            or not all(isfinite(x) and x >= 0 for x in response)
            or not all(a < b for a, b in zip(wavelengths, wavelengths[1:]))):
        raise ValueError(f"{label}: invalid samples")
    metadata = {k: params[k] for k in ("filterID", "components", "ProfileReference")}
    metadata.update(sha256=expected, samples=len(rows), rangeAngstrom=[wavelengths[0], wavelengths[-1]],
                    endpointTransmission=[response[0], response[-1]])
    return wavelengths, response, metadata


def coefficient(wavelengths, response, line, slope, subdivisions):
    if not wavelengths[0] < line < wavelengths[-1]:
        raise ValueError("Line is outside tabulated wavelengths")
    upper = bisect_right(wavelengths, line)
    lower = upper - 1
    fraction = (line - wavelengths[lower]) / (wavelengths[upper] - wavelengths[lower])
    line_response = response[lower] + fraction * (response[upper] - response[lower])

    def segment(left, right, t_left, t_right):
        step = (right - left) / subdivisions
        return step * fsum(
            (0.5 if i in (0, subdivisions) else 1.0)
            * (left + i * step) * (t_left + (t_right - t_left) * (i / subdivisions))
            * ((left + i * step) / line) ** slope
            for i in range(subdivisions + 1)
        )

    integral = fsum(segment(a, b, t1, t2) for a, b, t1, t2 in
                    zip(wavelengths[:-1], wavelengths[1:], response[:-1], response[1:], strict=True))
    return line * line_response / integral


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--profiles", type=Path, default=BASE)
    args = parser.parse_args()
    curves = {label: read_curve(label, args.profiles) for label in FILTERS}
    rows = []
    for line, nominal in LINES.items():
        velocities = (-100, 0, 100) if line == "Halpha" else (0,)
        for velocity in velocities:
            wavelength = nominal * (1 + velocity / 299792.458)
            for slope in (-2, 0, 2):
                k = {}
                for label, (grid, transmission, _) in curves.items():
                    value = coefficient(grid, transmission, wavelength, slope, 16)
                    refined = coefficient(grid, transmission, wavelength, slope, 32)
                    scaled = coefficient(grid, tuple(3 * x for x in transmission), wavelength, slope, 32)
                    if not (isclose(value, refined, rel_tol=1e-6) and
                            isclose(refined, scaled, rel_tol=1e-12)):
                        raise ValueError("Integration or gain invariance failed")
                    k[label] = refined
                row = dict(line=line, velocityKmS=velocity, slopeF_lambda=slope,
                           wavelengthAngstrom=wavelength, contrastPerAngstrom=k,
                           ztfToPs1=k["ZTF.r"] / k["PS1.r"])
                if line == "Halpha" and velocity == 0:
                    row["lineToContinuumPercent"] = {
                        label: {str(ew): 100 * ew * value for ew in (10, 30, 100, 300)}
                        for label, value in k.items()
                    }
                rows.append(row)
    print(json.dumps({"schema": 1, "profiles": {key: value[2] for key, value in curves.items()},
                      "rows": rows}, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
