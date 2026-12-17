from collections import Counter
from hashlib import sha256
import json
from math import acos, ceil, cos, pi, radians, sin, sqrt
from pathlib import Path

root = Path(__file__).resolve().parent

def area(radius):
    return 4 * pi * sin(radius / 2) ** 2

def intersect_latitudes(by, radius, south, north, nodes):
    low = max(by - radius, south)
    high = min(by + radius, north)
    if low >= high:
        return 0.0
    if low == by - radius and high == by + radius:
        return 1.0
    # Smooth the square-root behavior at the endpoints with a cosine substitution.
    width = high - low
    subtotal = 0.0
    for index in range(nodes):
        t = pi * (index + 0.5) / nodes
        latitude = low + width * (1 - cos(t)) / 2
        cos_angle = (cos(radius) - sin(by) * sin(latitude)) / (cos(by) * cos(latitude))
        subtotal += acos(max(-1.0, min(1.0, cos_angle))) * cos(latitude) * width * sin(t)
    return subtotal * pi / nodes / area(radius)

def main():
    raw = (root / "protocollo.json").read_bytes()
    protocol = json.loads(raw)
    parent_raw = (root / "fasci-v256.json").read_bytes()
    assert sha256(parent_raw).hexdigest() == protocol["beamSelectionSha256"]
    parent = json.loads(parent_raw)
    radius_deg = parent["nominalBeamRadiusDeg"]
    coverage = parent["minimumCoverage"]
    radius = radians(radius_deg)
    west, east, bottom, top = protocol["surveyStrip"]
    assert -90 < bottom < top < 90
    rows = []
    for beam in parent["areas"]:
        lon, lat = beam["galactic"]
        longitude_extent = 90 - 180 * acos(sin(radius) / cos(radians(lat))) / pi
        assert west < lon - longitude_extent and lon + longitude_extent < east
        trials = [
            intersect_latitudes(radians(lat), radius, radians(bottom), radians(top), nodes)
            for nodes in protocol["quadratureNodes"]
        ]
        assert abs(trials[0] - trials[1]) < 1e-6
        rows.append(dict(region=beam["region"], id=beam["id"], l=lon, b=lat,
                         nominalStripFraction=round(trials[1], 8), nominalMeetsCoverage=trials[1] >= coverage))
    assert Counter(x["region"] for x in rows) == {"IC1396": 13, "IC1805": 16}
    one_fiber = area(radians(protocol["fiberDiameterArcsec"] / 7200)) / area(radius)
    plate = one_fiber * protocol["fibersPerPlate"]
    hypothetical_campaign = plate * sum(protocol["platesFirstThreeYears"])
    assert 0 < plate < hypothetical_campaign < coverage
    print(json.dumps(dict(protocolSha256=sha256(raw).hexdigest(), beams=rows,
          stripPassCounts=dict(Counter(x["region"] for x in rows if x["nominalMeetsCoverage"])),
          minimumDisjointFibersForCoverage=ceil(coverage / one_fiber),
          idealizedSinglePlateFractionUpperBound=plate,
          idealizedFirstThreeYearsFractionUpperBound=hypothetical_campaign,
          observedFiberCoordinatesChecked=False, absoluteContinuumCalibrated=False,
          nativeRuns=0, scientificClosures=0), indent=2, sort_keys=True))

if __name__ == "__main__":
    main()
