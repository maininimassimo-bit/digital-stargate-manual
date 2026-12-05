"""Check EFOSC2 nominal slit geometry with the archived 3.6 m convention."""
import hashlib
import json
from pathlib import Path
import sys

root, runtime, output = map(Path, sys.argv[1:])
sys.path.insert(0, str(runtime))
from astropy.coordinates import SkyCoord
from astropy.io import fits

positions = root.parent / "BKL046-NGC1850-WiFeS-copertura-coppia-20261204/riscontro.json"
source_bytes = positions.read_bytes()
source_hash = hashlib.sha256(source_bytes).hexdigest()
if source_hash != "63d4042defdc0a6e365842e8b3b06eded35085aa5e08077ca3077648d4bcc44d":
    raise ValueError("Coordinates evidence differs")
coords = json.loads(source_bytes)["coords"]
frames = json.loads((root / "efosc2-grezzi-rosso.json").read_bytes())
results = []
for record in frames:
    file = root / record["file"]
    if hashlib.sha256(file.read_bytes()).hexdigest() != record["sha256"]:
        raise ValueError(f"Raw FITS differs: {file.name}")
    hdr = fits.getheader(file)
    if (hdr["ESO INS GRIS1 NAME"], hdr["ESO INS SLIT1 NAME"], hdr["ESO ADA POSANG"]) != ("Gr#6", "slit#1.5", 0.0):
        raise ValueError("Unexpected EFOSC2 configuration")
    if any(abs(hdr[f"ESO ADA ABSROT {end}"] - 270.0) > 0.1 for end in ("START", "END")):
        raise ValueError("Rotator was not near its mechanical default")
    rows = {}
    for label, key in (("617", "4661271076597871488"), ("61", "4661271072268077952")):
        offsets = []
        for coordinate in ("icrsGaia2016", "icrsPropagated"):
            target = SkyCoord(*coords[key][coordinate], unit="deg")
            for frame in ("icrs", "fk5"):
                centre = SkyCoord(hdr["RA"], hdr["DEC"], frame=frame, unit="deg").icrs
                east, north = centre.spherical_offsets_to(target)
                offsets.append((east.arcsec, north.arcsec))
        rows[label] = {
            "minAbsoluteCrossSlitArcsec": min(abs(north) for _, north in offsets),
            "minAbsoluteAlongSlitArcsec": min(abs(east) for east, _ in offsets),
            "offsetsEastNorthArcsec": offsets,
        }
    results.append({
        "id": record["id"], "rawSha256": record["sha256"], "nominalSlitPaDeg": 90,
        "slitWidthArcsec": 1.5, "nominalSlitLengthArcsec": 300, "targets": rows,
    })
report = {
    "scope": "Nominal sky geometry inferred from the 3.6m EFOSC2 default alignment, checked against archived rotator keywords. FITS axes are pixel axes. No astrometric acquisition solution is asserted.",
    "orientationSource": "https://www.ls.eso.org/lasilla/sciops/3p6/efosc/docs/ObsAcq.html",
    "slitsSource": "https://www.ls.eso.org/lasilla/Telescopes/3p6/efosc/docs/Efosc2Slits.html",
    "coordinateSha256": source_hash, "frames": results,
}
with output.open("x", encoding="utf-8", newline="\n") as stream:
    json.dump(report, stream, sort_keys=True, indent=2)
    stream.write("\n")
print(json.dumps({row["id"]: {k: [round(v["minAbsoluteAlongSlitArcsec"], 3), round(v["minAbsoluteCrossSlitArcsec"], 3)] for k, v in row["targets"].items()} for row in results}))