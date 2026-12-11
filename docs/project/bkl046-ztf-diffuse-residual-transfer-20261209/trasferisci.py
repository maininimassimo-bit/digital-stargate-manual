"""Transfer the frozen detector-coordinate residual replay to Orion and M20."""
from csv import DictReader
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import json
import sys


def verified(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Hash mismatch: {path}")
    return data


root = Path(__file__).parent
authority = "f969fd4523d2e3aa379fb3fb31d1acf8d2d0312ea002a062c2b6d92b86e762fb"
plan = json.loads(verified(root / "protocollo.json", authority))
archive, cygnus, runtime, output = map(Path, sys.argv[1:])
engine = cygnus / "analizza.py"
source = verified(engine, plan["engineSha256"]).decode("utf-8")
baseline = json.loads(verified(cygnus / "riscontro.json", plan["cygnusReceiptSha256"]))
manifest = json.loads(verified(archive / "acquisizione-v3.json", plan["manifestSha256"]))
sys.path.insert(0, str(runtime))
import numpy as np
from astropy.io import fits


def visits(field):
    name = field["name"]
    pairs = [row["referenceIds"] for row in manifest["completePairs"] if row["field"] == name]
    if pairs != field["pairs"]:
        raise ValueError(f"Pair mismatch: {name}")
    nights = [night for pair in pairs for night in pair]
    csv = verified(root / f"metadati-{field['metadata']}.csv", field["sha256"]).decode("utf-8")
    rows = list(DictReader(csv.splitlines()))
    if sorted(row["filefracday"] for row in rows) != sorted(nights):
        raise ValueError(f"Metadata roster mismatch: {name}")
    catalog = {row["filefracday"]: row for row in rows}
    previous = [row for row in manifest["inputs"] if row["field"] == name]
    expected = {(night, role) for night in nights for role in ("science", "mask")}
    roster = {(row["referenceId"], row["role"]): row for row in previous}
    if set(roster) != expected or len(previous) != len(expected):
        raise ValueError(f"FITS roster mismatch: {name}")
    result = []
    origins = []
    for night in nights:
        meta = catalog[night]
        if (int(meta["field"]), int(meta["ccdid"]), int(meta["qid"]), meta["filtercode"],
                float(meta["exptime"])) != (field["field"], 8, 1, "zr", 30.0):
            raise ValueError(f"Unexpected detector/band/exposure: {night}")
        images = []
        wcs = []
        keys = ("CRPIX1", "CRPIX2", "CRVAL1", "CRVAL2", "CD1_1", "CD1_2", "CD2_1", "CD2_2")
        for role in ("science", "mask"):
            record = roster[night, role]
            blob = verified(archive / "ritagli" / record["path"], record["sha256"])
            if len(blob) != record["bytes"] or abs(record["header"]["obsjd"] - float(meta["obsjd"])) > 1e-8:
                raise ValueError(f"Visit identity mismatch: {night}")
            with fits.open(BytesIO(blob), memmap=False) as image:
                plane = image[0]
                if tuple(reversed(record["header"]["shape"])) != plane.data.shape:
                    raise ValueError(f"Shape mismatch: {night}")
                if role == "science" and (plane.header["FILTER"], plane.header["BUNIT"],
                                           plane.header["EXPTIME"]) != ("ZTF_r", "Data Value", 30.0):
                    raise ValueError(f"Unexpected science units: {night}")
                images.append(plane.data.copy())
                wcs.append(np.array([plane.header[key] for key in keys]))
        np.testing.assert_allclose(wcs[0], wcs[1], rtol=0, atol=1e-10)
        catalog_wcs = [float(meta[key]) for key in ("crval1", "crval2", "cd11", "cd12", "cd21", "cd22")]
        np.testing.assert_allclose(wcs[0][2:], catalog_wcs, rtol=0, atol=1e-8)
        offset = np.array([float(meta[key.lower()]) for key in keys[:2]]) - wcs[0][:2]
        integer = np.rint(offset).astype(int)
        np.testing.assert_allclose(offset, integer, rtol=0, atol=1e-6)
        x, y = map(int, integer)
        heights = {image.shape for image in images}
        if len(heights) != 1 or min(x, y) < 0:
            raise ValueError(f"Invalid crop in detector coordinates: {night}")
        height, width = images[0].shape
        result.append((x, y, x + width, y + height, *images))
        origins.append({"night": night, "originXY": [x, y], "shapeYX": [height, width]})
    return result, origins


original_argv = sys.argv
tools = {"__file__": str(engine)}
try:
    sys.argv = [str(engine), str(runtime)]
    exec(compile(source[:source.index("\nsensitivity_pin = ")], str(engine), "exec"), tools)
finally:
    sys.argv = original_argv

measured = []
for field in plan["fields"]:
    tools["plan"]["pairs"] = field["pairs"]
    images, origins = visits(field)
    cells = tools["detector_cells"](images)
    measurements = [tools["cohort"](cells, threshold) for threshold in plan["thresholds"]]
    measured.append({"field": field["name"], "detector": "CCD08 Q1", "origins": origins,
                     "primary": measurements[0], "sensitivity": measurements[1:]})
receipt = {"schema": plan["schema"], "protocolSha256": authority, "engineSha256": plan["engineSha256"],
           "cygnusReceiptSha256": plan["cygnusReceiptSha256"], "archiveManifestSha256": plan["manifestSha256"],
           "cygnusPrimary": baseline["primary"], "transfer": measured,
           "nativeExecutions": 0, "scientificClosures": 0}
with output.open("x", encoding="utf-8", newline="\n") as writer:
    writer.write(json.dumps(receipt, sort_keys=True, indent=2, allow_nan=False) + "\n")

