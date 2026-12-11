from collections import defaultdict
from datetime import datetime
from itertools import groupby
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

sys.path.insert(0, sys.argv.pop(1))

import numpy as np
from astropy.io import fits
from astropy.wcs import WCS


def image_hdu(hdus):
    image, = (hdu for hdu in hdus if hdu.header.get("NAXIS") == 2 and hdu.is_image)
    return image


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def checked_json(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Input changed: {path}")
    return json.loads(raw)


def freeze(path, result):
    data = (json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError(f"Replay differs: {path}")
    else:
        with path.open("xb") as stream:
            stream.write(data)


def main():
    base, geometry_file, gaia_file, capture = map(Path, sys.argv[1:])
    geometry_hash = "c927342ac9b9a1755034adb45cd060a4345861bd3683ed6d1ab14f2fd9bfe61a"
    gaia_hash = "e205be51911ba9d4ea5a8132c0ec2dc2133f5049049e02da0f0531be75912071"
    geometry = checked_json(geometry_file, geometry_hash)
    gaia = checked_json(gaia_file, gaia_hash)
    if not gaia["associationPassed"] or digest(capture) != geometry["captureZip"]:
        raise ValueError("IC 1805 certificate or capture changed")
    with ZipFile(capture) as archive, archive.open(gaia["field"]["fitsMember"]) as stream:
        header = fits.Header.fromfile(stream)
    header_hash = sha256(header.tostring().encode("ascii")).hexdigest()
    if header_hash != gaia["inputs"]["header"]:
        raise ValueError("FITS astrometric header changed")

    grid = np.array([(x, y) for y in range(12) for x in range(16)])
    cell = geometry["cell"]
    if geometry["shape"] != [16 * cell, 12 * cell]:
        raise ValueError("Grid dimensions changed")
    binned = grid * cell + (cell - 1) / 2 + geometry["origin"]
    shape = np.array(gaia["field"]["shape"])
    affine = np.array(gaia["associations"]["affine"])
    signs = np.array(gaia["associations"]["reflection"])
    if abs(np.linalg.det(affine[1:])) < 1:
        raise ValueError("Degenerate astrometric transform")
    image_wcs = WCS(header, naxis=2)

    def sky_for(points):
        projected = ((points - affine[0]) @ np.linalg.inv(affine[1:])) * 1024 + shape / 4
        mirror_center = (shape / 2 - 1) / 2
        projected = (projected - mirror_center) * signs + mirror_center
        native = 2 * projected + 0.5
        return image_wcs.pixel_to_world(*native.T).galactic

    fractions = np.linspace(-0.5, 0.5, 9)
    offsets = np.array([(x, y) for y in fractions for x in fractions])
    sample_sky = sky_for((binned[:, None, :] + offsets * cell).reshape(-1, 2))
    protocol = dict(schema="BKL046_IC1805_IGAPS_CONFIDENCE_V1",
                    axes=["DIFFUSE_BACKGROUND/1", "DIFFUSE_BACKGROUND/3"],
                    geometrySha256=geometry_hash, gaiaSha256=gaia_hash, sourceHeaderSha256=header_hash,
                    densityPerAxis=9, minCellFraction=0.9, minPerPartition=12,
                    calibration="IGAPS-UNIFORM", maxPairMinutes=20,
                    confidenceLowerBounds=[1, 50, 80],
                    matching="Same IGAPS field label, r_i near Halpha in time. Validate CCD by IMAGEID and detector label. Require both confidence pixels to meet the bound at the same sky position.",
                    scope="Geometric and detector-confidence support, without exposure intensities.")
    freeze(base / "protocollo.json", protocol)
    candidates = json.loads((base / "candidati.json").read_bytes())
    if (candidates["geometrySha256"], candidates["gaiaSha256"], candidates["sourceHeaderSha256"]
            ) != (geometry_hash, gaia_hash, header_hash):
        raise ValueError("Candidate geometry changed")
    headers = json.loads((base / "acquisizione-header.json").read_bytes())
    maps = json.loads((base / "acquisizione-confmap.json").read_bytes())
    entries = defaultdict(dict)
    errors = {}
    excluded_maps = {}
    rows = sorted(candidates["rows"], key=lambda row: row["confmap"])
    for map_id, group in groupby(rows, key=lambda row: row["confmap"]):
        map_receipt = maps[map_id]
        path = base / "confmap" / map_receipt["file"]
        if digest(path) != map_receipt["sha256"]:
            raise ValueError(f"Confidence map changed: {map_id}")
        confidence_by_chip = {}
        with fits.open(path, memmap=False) as confmap:
            if confmap[0].header.get("MASKTYPE") != 2:
                excluded_maps[map_id] = dict(maskType=confmap[0].header.get("MASKTYPE"),
                                             associatedRows=sum(1 for _ in group))
                continue
            for row in group:
                key = f'{row["run"]}-{row["ccd"]}'
                receipt = headers[key]
                header_path = base / "header" / receipt["file"]
                if digest(header_path) != receipt["sha256"]:
                    raise ValueError(f"Header changed: {key}")
                with header_path.open("rb") as stream:
                    fits.Header.fromfile(stream)
                    h = fits.Header.fromfile(stream)
                ccd = row["ccd"]
                conf = confmap[ccd]
                shape = h["ZNAXIS1"], h["ZNAXIS2"]
                band = h["WFFBAND"].strip().lower()
                expected_band = {"halpha": "halpha", "r_i": "r", "i": "i"}[row["band"]]
                same_identity = (h["RUN"] == row["run"] and h["IMAGEID"] == ccd
                                 and conf.header["IMAGEID"] == ccd
                                 and h["CCDNAME"] == conf.header["CCDNAME"]
                                 and h["CONFMAP"].lstrip("/") == map_id.lstrip("/")
                                 and (conf.header["NAXIS1"], conf.header["NAXIS2"]) == shape
                                 and band == expected_band)
                if not same_identity or h["FLUXCAL"] != protocol["calibration"]:
                    errors[key] = dict(identity=same_identity, fluxcal=h.get("FLUXCAL"),
                                       imageBand=band, expectedBand=expected_band)
                    continue
                coordinates = np.column_stack(WCS(h, naxis=2).world_to_pixel(sample_sky))
                finite = np.isfinite(coordinates).all(axis=1)
                valid = finite & (coordinates >= -0.5).all(axis=1) & (
                    coordinates < np.array(shape) - 0.5).all(axis=1)
                px = np.floor(coordinates[valid] + 0.5).astype(int)
                if ccd not in confidence_by_chip:
                    confidence_by_chip[ccd] = conf.data
                confidence = np.zeros(len(sample_sky), dtype=np.int16)
                confidence[valid] = confidence_by_chip[ccd][px[:, 1], px[:, 0]]
                stamp = datetime.fromisoformat(row["utc"].rstrip("Z"))
                entry = entries[row["field"]].setdefault(
                    (row["band"], row["run"]), dict(date=stamp, conf=confidence))
                if entry["date"] != stamp:
                    raise ValueError(f"Timestamp differs across CCDs: {key}")
                entry["conf"] = np.maximum(entry["conf"], confidence)

    x, y = grid.T
    parity = (x + y) % 2
    held_out = {"parity0": parity == 1, "parity1": parity == 0, "left": x < 2,
                "right": x >= 14, "top": y < 2, "bottom": y >= 10}
    pairs = {}
    for field, runs in sorted(entries.items()):
        for (band, run), line in runs.items():
            if band != "halpha":
                continue
            for (b, r), continuum in runs.items():
                if b != "r_i" or abs((line["date"] - continuum["date"]).total_seconds()) > 20 * 60:
                    continue
                pairs[(field, run, r)] = np.minimum(line["conf"], continuum["conf"])
    if not pairs:
        raise ValueError("No Halpha/r_i pairs")
    confidence = np.maximum.reduce(list(pairs.values()))
    results = {}
    for bound in protocol["confidenceLowerBounds"]:
        ok = (confidence >= bound).reshape(len(grid), len(offsets))
        count = ok.sum(axis=1)
        support = count >= protocol["minCellFraction"] * len(offsets)
        folds = {name: dict(training=int((~held & support).sum()), validation=int((held & support).sum()))
                 for name, held in held_out.items()}
        retain = int(support.sum())
        results[str(bound)] = dict(cells=retain, fullyCovered=int((count == len(offsets)).sum()),
                                   folds=folds, meetsSpatialMinimum=all(
                                       min(row.values()) >= protocol["minPerPartition"] for row in folds.values()),
                                   validSamplesPerCell=count.tolist())
    report = dict(schema=protocol["schema"], uniqueFields=len({p[0] for p in pairs}), pairs=[
                      dict(field=key[0], halphaRun=key[1], rRun=key[2], jointSites=int((val > 0).sum()))
                      for key,val in sorted(pairs.items())], results=results,
                  headersAcquired=len(headers), headersAnalyzed=len(rows)-sum(m["associatedRows"] for m in excluded_maps.values()),
                  confidenceMapsAcquired=len(maps), confidenceMapsAccepted=len(maps)-len(excluded_maps),
                  candidateReceiptSha256=digest(base / "candidati.json"),
                  headerReceiptSha256=digest(base / "acquisizione-header.json"),
                  confidenceReceiptSha256=digest(base / "acquisizione-confmap.json"),
                  incompatibleHeaders=errors, excludedMaps=excluded_maps, scienceClosures=0, nativeExecutions=0)
    freeze(base / "riscontro-finale.json", report)
    print(json.dumps(dict(pairs=len(pairs), fields=report["uniqueFields"], errors=len(errors), results={
        k: {name: value for name,value in row.items() if name!="validSamplesPerCell"} for k,row in results.items()})))


if __name__ == "__main__":
    main()

