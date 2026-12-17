from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy

root = Path(__file__).resolve().parent
spatial = runpy.run_path(str(root / "acquisisci-cerchi.py"))
SkyCoord = spatial["SkyCoord"]

def main():
    raw = (root / "protocollo-cerchi.json").read_bytes()
    protocol = json.loads(raw)
    selection = (root / "fasci-v256.json").read_bytes()
    assert sha256(selection).hexdigest() == protocol["selectionSha256"]
    beams = json.loads(selection)["areas"]
    receipt = (root / "acquisizione-cerchi.json").read_bytes()
    expected = json.loads(receipt)
    assert Counter(beam["region"] for beam in beams) == {"IC1805": 16, "IC1396": 13}
    data = {}
    for name in ("IC1805", "IC1396", "positive-cube"):
        contents = (root / f"{name}-cerchio.csv").read_bytes()
        assert sha256(contents).hexdigest() == expected[name]["sha256"]
        data[name] = spatial["read_table"](contents)
        assert len(data[name]) == expected[name]["rows"]
        assert all(int(row["calibrationLevel"]) >= 2 for row in data[name])
    assert {(r["productID"], r["energy_bandpassName"]) for r in data["positive-cube"]} == {
        ("3064065z", "SN1"), ("3050771z", "SN4")}
    red = [r for r in data["positive-cube"] if r["energy_bandpassName"] == "SN4"][0]
    low, high = (float(val) for val in red["energy_bounds"].split())
    assert all(low < wavelength < high for wavelength in protocol["redRequiredMetres"])
    margins = {}
    for region in ("IC1805", "IC1396"):
        sql = protocol["queries"][region]
        assert "p.calibrationLevel >= 2" in sql
        match = re.search(r"CIRCLE\('ICRS', ([0-9.]+), ([0-9.]+), ([0-9.]+)\)", sql)
        ra, dec, radius = map(float, match.groups())
        center = SkyCoord(ra, dec, unit="deg", frame="icrs")
        extents = [center.separation(SkyCoord(*beam["galactic"], unit="deg", frame="galactic")).deg
                   + protocol["spatialCutDeg"] for beam in beams if beam["region"] == region]
        assert radius > max(extents) and not data[region]
        margins[region] = round(radius - max(extents), 8)
    print(json.dumps(dict(protocolSha256=sha256(raw).hexdigest(), receiptSha256=sha256(receipt).hexdigest(),
                archive="CADC CAOM2 CFHT SITELLE", beams=len(beams), enclosingCircleMarginsDeg=margins,
                calibratedCandidatesIc1805=len(data["IC1805"]), calibratedCandidatesIc1396=len(data["IC1396"]),
                calibratedPositiveControlProducts=len(data["positive-cube"]), redPositiveControlProduct="3050771z",
                calibratedContinuumAvailable=False, nativeRuns=0, scientificClosures=0),
                indent=2, sort_keys=True))

if __name__ == "__main__":
    main()
