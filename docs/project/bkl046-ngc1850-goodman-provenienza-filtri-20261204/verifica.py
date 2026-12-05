"""Identify the actual filter configuration in the pinned NOIRLab originals."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

root, runtime, output = map(Path, sys.argv[1:])
sys.path.insert(0, str(runtime))
from astropy.io.fits import open as open_fits

calibration = root / "BKL046-NGC1850-Goodman-calibrazioni-20261204"
previous = root / "BKL046-NGC1850-archivi-Australia-Gemini-20261204"
manifest = (calibration / "acquisizione.json").read_bytes()
manifest_pin = "f6eec5ac69e3db41036db6c6fd3a85cc3515ee82b124c274f345d318c08f7101"
if sha256(manifest).hexdigest() != manifest_pin:
    raise ValueError("Acquisition manifest differs")
records = []
for item in json.loads(manifest)["files"]:
    if item["category"] == "bias":
        continue
    path = (previous if item["source"] == "previous" else calibration) / item["name"]
    data = path.read_bytes()
    if sha256(data).hexdigest() != item["sha256"]:
        raise ValueError(f"Original differs: {path.name}")
    with open_fits(BytesIO(data), memmap=False) as hdus:
        primary, image = hdus[0].header, hdus[1].header
        actual = (primary["DTPROPID"], primary["DTINSTRU"], image["FILTER"], image["FILTER2"], image["CAMERA"])
        expected = ("2017B-0147", "goodman", item["filter"], "<NO FILTER>", "Si 1110-111")
        if actual != expected:
            raise ValueError(f"Optical configuration differs: {path.name}")
        metadata = {k: image[k] for k in ("FILTER", "FILTER2", "CAMERA", "CAM_ANG", "CAM_TEMP")}
        records.append(dict(number=item["number"], utc=primary["DATE-OBS"],
                            originalSha256=item["sha256"], kind=item["category"], metadata=metadata,
                            filterRelatedCards=[card.keyword for card in image.cards
                                                if "FILT" in card.keyword or "FILTER" in card.comment.upper()]))
if len(records) != 16 or sum(r["kind"] == "object" for r in records) != 7:
    raise ValueError("Unexpected frame roster")
report = dict(scope="FITS provenance only", archive="NOIRLab 2017B-0147",
              acquisitionManifestSha256=manifest_pin, records=records, responseCurvesVerified=0)
output.write_bytes((json.dumps(report, indent=2, sort_keys=True) + "\n").encode())