"""Verify the reduced sky counterpart and distinguish its fit from A826's external model."""
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET

root, work, runtime, output = map(Path, sys.argv[1:])
sys.path.insert(0, str(runtime))
import numpy as np
from astropy.io import fits

raw = "MUSE.2014-08-19T08:39:12.569"
science_ids = ("MUSE.2014-08-19T09:10:05.503", "MUSE.2014-08-19T09:21:26.136",
               "MUSE.2014-08-19T09:32:45.366", "MUSE.2014-08-19T09:44:05.439")
sky_id = "ADP.2016-07-14T14:17:17.849"
original = root / "BKL046-30Dor-A826-origine-e-archivio-20261204"
spectra = root / "BKL046-30Dor-OH-modelli-cielo-e-controlli-20261204"
pins = {
    "qc1-sci-single-20140818-20.html": "cb28e828f01c0aca6faa0a7a753bbe1e69de77c186a8a6f24c7c5070ca30d7a2",
    "sky-cube-datalink.xml": "64ae220c3a8e44b6fc3ac21a413a42a0d88ed5c66f8168eb53cb3904f911ef17",
    "sky-cube-index.csv": "a8446f787ce0bbf50b3997f9305f005cb30f8777456b5779fe53eb243fa6b7bd",
    "sky-cube-pipeline.log": "00627689b17ed901d35f18b2d180a0dd3c4d7c5a7e5b0a8e8a5d0d25a9849d1d",
    "sky-cube-whitelight.fits": "1ccb18ef10b394f3cddea8c7ba51148164f6071289d4d7ad8f69d016df74fbc4",
    "sky-cube-6551-6587.fits": "e9bf16d21d0c6aa6364b2269252d37fd8c675fc87063314c0b1e61d006462498",
    "pipeline-A826.log": "c2caec4efa2dd221b70891f1b3b0bd3e234b4c96b74d2f5f64e62d29a75a1b39",
    "A826.fits": "38cbce2f1540fe42cf1e6893e6c86f15710104b6b2add9faF02A966555CC6C7A".lower(),
}
def get(leaf, folder=work):
    data = (folder / leaf).read_bytes()
    if sha256(data).hexdigest() != pins[leaf]:
        raise ValueError(f"Different content: {leaf}")
    return data

csvrow, = csv.DictReader(get("sky-cube-index.csv").decode().splitlines())
if csvrow["dp_id"] != sky_id or csvrow["target_name"] != "SKY_for_30_Dor_A":
    raise ValueError("ObsCore identity changed")
xml = ET.fromstring(get("sky-cube-datalink.xml"))
table, = [t for t in xml.findall(".//{*}TABLE") if t.find(".//{*}TABLEDATA") is not None]
fields = [t.attrib["name"] for t in table.findall("{*}FIELD")]
links = [dict(zip(fields, [(item.text or "").strip() for item in row], strict=True))
         for row in table.findall(".//{*}TABLEDATA/{*}TR")]
if {row["ID"] for row in links} != {f"ivo://eso.org/ID?{sky_id}"}:
    raise ValueError("DataLink identity changed")
progenitor, = [row for row in links if row["semantics"] == "#progenitor"]
if not progenitor["access_url"].endswith("/" + raw):
    raise ValueError("Different raw progenitor")
aux = [row for row in links if row["semantics"] == "#auxiliary"]
if {item["eso_category"] for item in aux} != {"ANCILLARY.IMAGE.WHITELIGHT", "ANCILLARY.README", "ANCILLARY.PREVIEW"}:
    raise ValueError("Unexpected ancillary products")

lines = get("qc1-sci-single-20140818-20.html").decode().splitlines()
columns = [c.strip() for c in lines[0].strip().split("!") if c.strip()]
qc = {}
for item in lines[1:]:
    cells = re.sub(r"<a [^>]+>[^<]+</a>", " ARCHIVE_LINK ", item).split()
    if not any((key + ".fits") in cells for key in (raw, *science_ids)):
        continue
    rec = dict(zip(columns, cells, strict=True))
    key = rec["arcfile"]
    if key in qc:
        raise ValueError("QC row duplicated")
    qc[key] = {k: rec[k] for k in ("mjd_obs", "pipefile", "final_product", "sky_file",
                                "sky_CONT_FLUX", "sky_NLINES", "data_type", "sky_YN", "pipe_id")}
if len(qc) != 5 or any(row["pipe_id"] != "muse/1.6.1" or int(row["sky_NLINES"]) != 44 for row in qc.values()):
    raise ValueError("Unexpected QC evidence")
if qc[raw + ".fits"]["data_type"] != "DATACUBE_SKY":
    raise ValueError("Different sky product type")
a_log = get("pipeline-A826.log", original).decode()
for item in science_ids:
    rows = [line for line in a_log.splitlines() if line.startswith(f"[{item}_pst.rblog]")]
    if sum("Loaded sky lines from" in r and f"/r.{raw}_sky_0001.fits" in r for r in rows) != 1:
        raise ValueError("Different science line-model input")
    if sum("Loaded sky continuum from" in r and f"/r.{raw}_sky_0002.fits" in r for r in rows) != 1:
        raise ValueError("Different science continuum-model input")
sky_log = get("sky-cube-pipeline.log").decode()
sky_offset, = re.findall(r"refraction index=1\+0, offset=(\d+\.\d+) Angstrom", sky_log)
a_offset, = re.findall(r"refraction index=1\+0, offset=(\d+\.\d+) Angstrom", a_log)
if len(re.findall(r"Starting master sky fit", sky_log)) != 1 or "--skymodel_fraction=0.5" not in sky_log:
    raise ValueError("Unexpected standalone sky-cube recipe")
with fits.open(io.BytesIO(get("sky-cube-whitelight.fits"))) as w:
    if w[0].header["ARCFILE"] != "ADP.2016-07-14T14:17:17.850.fits":
        raise ValueError("Different whitelight product")

def summaries(file, folder, artifact):
    with fits.open(io.BytesIO(get(file, folder))) as hdus:
        h = hdus[0].header
        if h["ARCFILE"] != artifact + ".fits":
            raise ValueError(f"Unexpected cube archive ID: {artifact}")
        if artifact == sky_id and h["PROV1"] != raw + ".fits":
            raise ValueError("SODA cutout points to a different sky input")
        data = hdus["DATA"].data.astype(float)
        var = hdus["STAT"].data.astype(float)
        header = hdus["DATA"].header
        unit = header["BUNIT"]
        if header["CTYPE3"] != "AWAV" or data.shape != var.shape or unit != "10**(-20)*erg/s/cm**2/Angstrom":
            raise ValueError("Unexpected spectral axis, variance or units")
        wav = header["CRVAL3"] + (np.arange(1, len(data) + 1) - header["CRPIX3"]) * header["CD3_3"]
    center = int(np.argmin(np.abs(wav - 6568.78)))
    if not (8 <= center < len(wav) - 8) or abs(float(wav[center]) - 6568.78) > .08:
        raise ValueError("Predeclared channel is absent")
    control_columns = np.array([center - 7, center - 6, center - 5, center + 5, center + 6, center + 7])
    common = np.isfinite(data[control_columns]).all(axis=0) & np.isfinite(data[center])
    continuum = np.mean(data[control_columns], axis=0)
    faint = common & (continuum <= np.quantile(continuum[common], .25))
    result = {}
    for shift in (-5, -4, 0, 4, 5):
        for half_sep in (1, 2):
            z = center + shift
            contrast = data[z] - .5 * (data[z - half_sep] + data[z + half_sep])
            variance = var[z] + .25 * (var[z - half_sep] + var[z + half_sep])
            selection = common & np.isfinite(contrast) & np.isfinite(variance) & (variance > 0)
            rows = {}
            for name, mask in (("full", selection), ("faintQuartile", selection & faint)):
                vals = contrast[mask]
                score = vals / np.sqrt(variance[mask])
                tile = [float(np.median(contrast[y:y+24,x:x+24][piece]))
                        for y in range(0, mask.shape[0], 24) for x in range(0, mask.shape[1], 24)
                        if (piece := mask[y:y+24,x:x+24]).sum() >= 48]
                rows[name] = {"pixels": int(mask.sum()), "median": float(np.median(vals)),
                              "q10": float(np.quantile(vals, .1)), "q90": float(np.quantile(vals, .9)),
                              "positiveFraction": float(np.mean(vals > 0)), "medianDiagonalNoiseScore": float(np.median(score)),
                              "tiles": len(tile), "medianTile": float(np.median(tile)),
                              "tilesPositive": sum(v > 0 for v in tile)}
            result[f"{shift}:{half_sep}"] = rows
    return {"id": artifact, "channelAirAngstrom": float(wav[center]), "pixelUnit": unit,
            "dimensions": list(data.shape), "spectralStepAngstrom": float(wav[center+1]-wav[center]),
            "centerAndControls": result}

report = {
    "schema": "BKL046_A826_PUBLIC_STANDALONE_SKY_REFERENCE_V1",
    "sourcePins": pins, "derivedSkyCubeObservation": csvrow, "derivedSkyCubeDataLinkSemantics": [r["semantics"] for r in links],
    "derivedSkyCubeAncillaryCategories": [r["eso_category"] for r in aux], "historicQc1Rows": qc,
    "externallyFittedSkyOffsetAngstrom": float(a_offset), "standaloneSkyCubeFitOffsetAngstrom": float(sky_offset),
    "standaloneSkyCubeUsesOwnFit": True,
    "a826ExternalModelProductsRecovered": False,
    "a826ExternalContinuumTotalAvailableFromQc1": True,
    "sky": summaries("sky-cube-6551-6587.fits", work, sky_id),
    "science": summaries("A826.fits", spectra, "ADP.2016-07-14T14:17:17.826"),
    "variancesUsedForDescriptiveScoreOnly": True,
    "sameFieldOrPairedSpaxels": False, "nativeExecutions": 0, "scientificClosures": 0,
}
with output.open("x", encoding="utf-8", newline="\n") as f:
    print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False), file=f)
