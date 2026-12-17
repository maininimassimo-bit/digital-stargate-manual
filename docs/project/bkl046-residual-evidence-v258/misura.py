import csv
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
import astropy
from astropy.coordinates import SkyCoord
import astropy.units as u
import numpy as np

root = Path(__file__).resolve().parent

def pinned(name, expected):
    raw = (root / name).read_bytes()
    assert sha256(raw).hexdigest() == expected
    return raw

def read_catalog(raw, expected_rows):
    lines = [line for line in raw.decode().splitlines() if line.strip() and not line.startswith("#")]
    rows = list(csv.DictReader([lines[0], *lines[3:]], delimiter="\t"))
    assert len(rows) == expected_rows and all(row["ObsID"].strip() for row in rows)
    return SkyCoord(
        [float(row["RAJ2000"]) for row in rows],
        [float(row["DEJ2000"]) for row in rows],
        unit="deg", frame="fk5", equinox="J2000",
    ).galactic

def mosaic_samples(config, steps):
    center = SkyCoord(*config["centerIcrsDeg"], unit="deg", frame="fk5", equinox="J2000").icrs
    half_x, half_y = np.tan(np.deg2rad(np.array(config["mosaicWidthHeightArcmin"]) / 120))
    scale = (np.arange(steps) + 0.5) * 2 / steps - 1
    x, y = np.meshgrid(scale * half_x, scale * half_y)
    rho = np.hypot(x, y)
    sky = center.directional_offset_by(np.arctan2(x, y) * u.rad, np.arctan(rho) * u.rad).galactic
    solid_angle = (4 * half_x * half_y / steps**2) * (1 + rho**2) ** (-1.5)
    return sky, solid_angle

def main():
    config_raw = (root / "protocollo.json").read_bytes()
    config = json.loads(config_raw)
    beams = json.loads(pinned("fasci-v256.json", config["beamSha256"]))
    catalog = read_catalog(pinned("lamost-z2025.tsv", config["catalogSha256"]), config["catalogRows"])
    radius = beams["nominalBeamRadiusDeg"]
    area = 4 * np.pi * np.sin(np.deg2rad(radius) / 2) ** 2
    samples = [mosaic_samples(config, steps) for steps in config["sampleGridSteps"]]
    results = []
    for beam in beams["areas"]:
        center = SkyCoord(*beam["galactic"], unit="deg", frame="galactic")
        distances = center.separation(catalog).deg
        coverage = [
            float(weights[center.separation(sky).deg <= radius].sum() / area)
            for sky, weights in samples
        ]
        assert abs(coverage[1] - coverage[0]) < 0.0002
        results.append(dict(region=beam["region"], id=beam["id"],
                            lamostRows=int((distances <= radius).sum()),
                            nearestLamostDeg=round(float(distances.min()), 6),
                            approximateSpIOMMBeamFraction=round(coverage[1], 7)))
    assert len(results) == 29
    print(json.dumps(dict(protocolSha256=sha256(config_raw).hexdigest(),
          astropy=astropy.__version__, numpy=np.__version__, beams=results, catalogRows=len(catalog),
          lamostBeamsWithHits=sum(row["lamostRows"] > 0 for row in results),
          nearestLamostDeg=min(row["nearestLamostDeg"] for row in results),
          maximumSpIOMMBeamFraction=max(row["approximateSpIOMMBeamFraction"] for row in results),
          calibratedContinuumAvailable=False, nativeRuns=0, scientificClosures=0), indent=2, sort_keys=True))

if __name__ == "__main__":
    main()
