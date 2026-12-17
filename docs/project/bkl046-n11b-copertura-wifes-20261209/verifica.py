"""Screen published WiFeS pointing centers against the frozen N11B apertures."""
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import runpy
import sys

from astropy.coordinates import SkyCoord
from astropy import units as u


SOURCE = "https://arxiv.org/html/2403.02013"
SOURCE_SHA256 = "6887d9a669d86c0ce4ceee7688f7ddaefcb70bb24765fab407b7d52ffbf4959a"
TABLES = {"Sx3.T2.10", "Sx3.T3.2"}


class TableCoordinates(HTMLParser):
    def __init__(self):
        super().__init__()
        self.table = None
        self.row = None
        self.cell = None
        self.coordinates = {key: [] for key in TABLES}

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            identity = dict(attrs).get("id")
            self.table = identity if identity in TABLES else None
        if self.table and tag == "tr":
            self.row = []
        if self.row is not None and tag in {"td", "th"}:
            self.cell = []

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if self.cell is not None and tag in {"td", "th"}:
            self.row.append("".join(self.cell).strip())
            self.cell = None
        if self.row is not None and tag == "tr":
            try:
                coordinates = tuple(map(float, self.row[:2]))
            except ValueError:
                pass
            else:
                if len(coordinates) == 2 and 0 <= coordinates[0] < 360 and -90 <= coordinates[1] <= 90:
                    self.coordinates[self.table].append(coordinates)
            self.row = None
        if tag == "table":
            self.table = None


def main(source):
    raw = source.read_bytes()
    if sha256(raw).hexdigest() != SOURCE_SHA256:
        raise ValueError("arXiv HTML differs from the analyzed snapshot")
    parser = TableCoordinates()
    parser.feed(raw.decode("utf-8"))
    prior = Path(__file__).resolve().parents[1] / "BKL046-N11B-Ricerca-Visite-F660N-20261209/verifica.py"
    if sha256(prior.read_bytes()).hexdigest() != "5439ef96734d1346d793d891fe874dd1ef1a96e8f120b7fe202f822e4758d8ff":
        raise ValueError("Frozen aperture verifier differs")
    sky = runpy.run_path(str(prior))
    points = [sky["CENTER"], *sky["positions"]()]
    if len(points) != 88:
        raise ValueError("Unexpected frozen aperture roster")
    science = SkyCoord(*map(list, zip(*points)), unit="deg")
    field_radius = (38**2 + 25**2)**0.5 / 2
    results = {}
    for table, count in (("Sx3.T2.10", 58), ("Sx3.T3.2", 25)):
        rows = parser.coordinates[table]
        if len(rows) != count or len(set(rows)) != count:
            raise ValueError(f"Unexpected pointing roster for {table}")
        centers = SkyCoord(*map(list, zip(*rows)), unit="deg")
        # A circumscribed disc bounds the nominal rectangle for any field rotation.
        distances = centers[:, None].separation(science).to_value(u.arcsec)
        i = int(distances.min(axis=1).argmin())
        results[table] = {
            "publishedPointings": len(rows),
            "nearestPointingDegrees": rows[i],
            "nearestCenterToAnyFrozenPositionArcsec": float(distances[i].min()),
            "nearestPointingToScienceCenterArcsec": float(distances[i, 0]),
            "frozenCentersInsideNominalFieldAtAnyAngle": int((distances[i] <= 12.5).sum()),
            "frozenRadius5AperturesFullyInsideNominalFieldAtAnyAngle": int((distances[i] + 5 <= 12.5).sum()),
            "pointingsPotentiallyIntersectingRadius5Arcsec": int(
                (distances.min(axis=1) <= field_radius + 5).sum()),
        }
    return {
        "protocol": "BKL046_N11B_WIFES_PUBLISHED_POINTINGS_V1",
        "sourceUrl": SOURCE,
        "sourceSha256": SOURCE_SHA256,
        "frozenPositions": len(points),
        "nominalFieldArcsec": [38, 25],
        "nominalOuterRadiusArcsec": field_radius,
        "conservativeApertureRadiusArcsec": 5,
        "tables": results,
        "actualCubeFootprintsChecked": False,
        "completeArchiveSearch": False,
        "scientificClosure": False,
        "nativeExecutions": 0,
    }


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1])), indent=2, sort_keys=True))
