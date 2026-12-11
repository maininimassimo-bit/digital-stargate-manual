"""Recover missing original IRSA products, then crop to their paired WCS."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import urlopen
import warnings

root, frozen, known, runtime = map(Path, sys.argv[1:])
sys.path.insert(0, str(runtime))
import numpy as np
from astropy.io import fits
from astropy.wcs import FITSFixedWarning, WCS

warnings.filterwarnings("ignore", category=FITSFixedWarning)
code = frozen.read_text(encoding="utf-8-sig").split("if __name__", 1)[0]
env = {}
exec(compile(code, str(frozen), "exec"), env)
plan = env["frozen"](root)
plan_bytes = env["encode"](plan)
if (root / "piano.json").read_bytes() != plan_bytes:
    raise ValueError("Frozen cohort differs")
data = known.read_bytes()
if sha256(data).hexdigest() != env["ACQUIRER"]:
    raise ValueError("Changed original downloader")
client = data.decode("utf-8-sig").split("def main(", 1)[0]
client = client.replace("_zr_c08_o", "_zr_c{int(row['ccdid']):02d}_o")
client = client.replace("_q1_{ROLES[role]}", "_q{row['qid']}_{ROLES[role]}")
client = client.replace('(int(row["field"]),8,"ZTF_r",30)', '(int(row["field"]),int(row["ccdid"]),"ZTF_r",30)')
client = client.replace('== (1,-32,0)', '== (int(row["qid"]),-32,0)')
net = {}
exec(compile(client, str(known), "exec"), net)
net["CENTERS"] = {"Cygnus": ",".join(map(str, plan["center"]))}
store = root / "integrali"
store.mkdir(exist_ok=True)

def read_original(url, path):
    if path.exists():
        return path.read_bytes()
    for attempt in range(5):
        try:
            with urlopen(url, timeout=30) as reply:
                if urlsplit(reply.geturl()).hostname != "irsa.ipac.caltech.edu":
                    raise ValueError("Unexpected archive host")
                raw = reply.read(65*1024**2 + 1)
            if not raw.startswith(b"SIMPLE  =") or len(raw)>65*1024**2:
                raise ValueError("Invalid archive FITS payload")
            with path.open("xb") as file:
                file.write(raw)
            return raw
        except (HTTPError, URLError, TimeoutError) as error:
            if isinstance(error, HTTPError) and error.code not in (429, 500, 502, 503, 504):
                raise
            if attempt == 4:
                raise
            time.sleep(2)

def recover(row, role):
    stem, leaf, urls = net["paths"](plan, row, role)
    target = root / "ritagli" / leaf
    ticket = target.with_suffix(".json")
    if target.exists() and ticket.exists():
        return net["fetch"](root, plan, row, role)
    other = "mask" if role == "science" else "science"
    _, partner, _ = net["paths"](plan, row, other)
    reference = fits.getheader(root / "ritagli" / partner)
    url = urls[0].split("?", 1)[0]
    full = read_original(url, store / leaf)
    with fits.open(BytesIO(full), memmap=False) as hdus:
        image, header = hdus[0].data, hdus[0].header.copy()
        incoming, paired = WCS(header).celestial, WCS(reference).celestial
        height, width = reference["NAXIS2"], reference["NAXIS1"]
        x = np.array([0, (width-1)/2, width-1, 0, width-1])
        y = np.array([0, (height-1)/2, 0, height-1, height-1])
        u, v = incoming.world_to_pixel(paired.pixel_to_world(x, y))
        offset = np.array([u[0], v[0]]).round().astype(int)
        np.testing.assert_allclose(u-x, offset[0], rtol=0, atol=1e-5)
        np.testing.assert_allclose(v-y, offset[1], rtol=0, atol=1e-5)
        x0, y0 = offset
        if x0 < 0 or y0 < 0 or x0+width > image.shape[1] or y0+height > image.shape[0]:
            raise ValueError("Paired cutout outside original footprint")
        header["CRPIX1"] -= int(x0)
        header["CRPIX2"] -= int(y0)
        if "CHECKSUM" in header:
            del header["CHECKSUM"]
        if "DATASUM" in header:
            del header["DATASUM"]
        assembled = BytesIO()
        fits.PrimaryHDU(image[y0:y0+height, x0:x0+width], header=header).writeto(assembled)
    payload = assembled.getvalue()
    checked = net["check"](payload, row, stem, role, plan["fitCutoutArcsec"])
    record = {"field": plan["field"], "referenceId": row["filefracday"], "role": role, "path": leaf,
              "header": checked, "bytes": len(payload), "sha256": sha256(payload).hexdigest(),
              "originalURL": url, "originalSha256": sha256(full).hexdigest(), "originalBytes": len(full),
              "cropOriginXY": [int(x0), int(y0)], "cropReferenceLeaf": partner}
    with target.open("xb") as file:
        file.write(payload)
    with ticket.open("xb") as file:
        file.write(env["encode"](record))
    print("RECOVERED", leaf, flush=True)
    return record

with ThreadPoolExecutor(max_workers=2) as pool:
    jobs = [(row, role) for row in plan["nights"] for role in ("science", "mask")]
    entries = list(pool.map(lambda task: recover(*task), jobs))
for start in range(0, len(entries), 2):
    one, two = entries[start:start+2]
    if one["header"] != two["header"] or one["role"] == two["role"]:
        raise ValueError("Science and DQ headers differ")
with (root / "acquisizione.json").open("xb") as stream:
    stream.write(env["encode"]({"schema": "BKL046_ZTF_DIFFUSE_INDEPENDENT_ACQUISITION_V1",
                               "planSha256": sha256(plan_bytes).hexdigest(), "inputs": entries}))
