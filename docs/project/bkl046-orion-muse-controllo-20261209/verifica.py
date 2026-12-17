"""Screen an independent MUSE footprint and older ACS visits against fixed apertures."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
from urllib.request import Request, urlopen

from astropy.coordinates import SkyCoord
from astropy.io.fits import Header, getheader
from astropy import units as u
from astropy.wcs import WCS
import numpy as np


ROOT = Path(__file__).resolve().parent
ACS = ROOT.parent / "BKL046-ACS-F660N-Controllo-Archivio-20261209"
SOURCES = {
    "geometry": ("BKL046-Orion-F660N-Controllo-CCD-20261209/riscontro.json",
                 "043261b0146072498634dd051a89f84f2f4b7ae9d92cdaa2d25047ba2307ec4e"),
    "twoVisits": ("BKL046-Orion-F660N-Fotometria-Combinata-20261209/riscontro.json",
                  "11d471d1dd87dcff31f456213069af4969786eb23b351adededf84aff0a0e797"),
    "threeVisits": ("BKL046-Orion-F660N-Terza-Visita-20261209/riscontro.json",
                    "c36f25ebe7c364f86fb83ec751391623bedac8739c74fb78d0fad1fc158d00c4"),
}
MAPS = {
    "emnii6584_flux.fits": "9157b71243f987758bc842dcc3184bffd03696eb44ff7346ae5f301148108140",
    "emhalpha_flux.fits": "fb6659c6369ce2308032cd864b8f32bef5397087a6f4dfde1eaedfbe07389151",
}


def pinned(path, digest):
    payload = path.read_bytes()
    if sha256(payload).hexdigest() != digest:
        raise ValueError(f"Pin differs: {path.name}")
    return payload


def cube_wcs(folder, verify_remote):
    manifest = json.loads(pinned(ROOT / "cube-data-range.json",
                                 "5411be7009a90bcd814ac34a58b9895ac12f8898c38d70895a0e8920ac3759c7"))
    raw = pinned(folder / "cube-data-header.bin", manifest["sha256"])
    if len(raw) != manifest["prefixBytes"]:
        raise ValueError("Unexpected cube header length")
    if verify_remote:
        end = len(raw)-1
        request = Request(manifest["url"], headers={"Range": f"bytes=0-{end}", "If-Match": manifest["etag"]})
        with urlopen(request, timeout=20) as response:
            if (response.status != 206 or response.headers.get("ETag") != manifest["etag"]
                    or response.headers.get("Content-Range") != f"bytes 0-{end}/{manifest['remoteBytes']}"
                    or response.read(len(raw)+1) != raw):
                raise ValueError("Remote cube header differs")
    offset = manifest["imageHeaderOffset"]
    primary = Header.fromstring(raw[:offset].decode("ascii"))
    header = Header.fromstring(raw[offset:].decode("ascii"))
    if primary["INSTRUME"] != "MUSE" or primary["NAXIS"] != 0:
        raise ValueError("Unexpected instrument")
    return header, manifest


def measure_cube(center, cohorts, header):
    wcs = WCS(header).celestial
    if not wcs.has_celestial or wcs.pixel_shape != (header["NAXIS1"], header["NAXIS2"]):
        raise ValueError("Unexpected celestial WCS")
    results = {}
    for label, offsets in cohorts.items():
        points = center.spherical_offsets_by(offsets[:, 0]*u.arcsec, offsets[:, 1]*u.arcsec)
        x, y = wcs.world_to_pixel(points)
        inside = (x >= 0) & (x <= header["NAXIS1"]-1) & (y >= 0) & (y <= header["NAXIS2"]-1)
        results[label] = {"tested": len(points), "centersInRectangle": int(inside.sum()),
                          "xPixelMinMax": [float(x.min()), float(x.max())],
                          "minWestwardMissArcsecInTangentPlane": float(max(0, x.min()-(header["NAXIS1"]-1))
                                                                      * abs(header["CD1_1"])*3600)}
    return results


def main(output, folder, flag=None):
    if flag not in (None, "--verify-remote"):
        raise ValueError("Unsupported option")
    assets = {role: json.loads(pinned(ROOT.parent / path, digest)) for role, (path, digest) in SOURCES.items()}
    geometry = np.array(assets["geometry"]["geometryOffsetsEastNorthArcsec"])
    cohorts = {"acsTwoVisits": geometry[assets["twoVisits"]["reportByExtraBlurArcsec"]["1"]["apertureIndices"]],
               "acsThreeVisits": np.array(assets["threeVisits"]["resultByBlurArcsec"]["1"]["offsetsEastNorthArcsec"])}
    script = ACS / "verifica.py"
    pinned(script, "856fa9b6cef98aa27bdfb2abea14d39d02e2f5fadd08842985fbb25dcfcf695b")
    tools = runpy.run_path(str(script))
    origin, digest = tools["QUERIES"]["Orion"]
    center = SkyCoord(*map(float, origin.split(",")), unit="deg")
    _, rows = tools["visit_rows"](ACS / "Orion.xml", digest)
    cube, cube_receipt = cube_wcs(folder, flag == "--verify-remote")
    maps = {}
    for name, digest in MAPS.items():
        path = folder / name
        pinned(path, digest)
        header = getheader(path)
        maps[name] = {"sha256": digest, "bytes": path.stat().st_size,
                      "matchesCubeDimensions": all(header[axis] == cube[axis] for axis in ("NAXIS1", "NAXIS2")),
                      "hasCelestialWcs": WCS(header).has_celestial}
    old_visits = {}
    for (program, visit, band), row in rows.items():
        if program == "13419" or band != "F660N" or (program, visit, "F658N") not in rows:
            continue
        other = rows[program, visit, "F658N"]
        polygons = [tools["polygon"](entry, center) for entry in (row, other)]
        counts = {}
        for label, offsets in cohorts.items():
            groups = [np.logical_or.reduce([tools["is_inside"](*offsets.T, piece) for piece in poly])
                      for poly in polygons]
            counts[label] = int(np.logical_and.reduce(groups).sum())
        old_visits[f"{program}/{visit}"] = counts
    alternatives = {}
    for program, visit in (("9460", "02"), ("9898", "01")):
        for newer in ("02", "04", "06"):
            paired = [tools["polygon"](rows[p, v, band], center)
                      for p, v in (("13419", newer), (program, visit)) for band in ("F658N", "F660N")]
            grid = tools["common_grid"](paired)
            label = f"13419/{newer}+{program}/{visit}"
            if len(grid):
                alternatives.update(measure_cube(center, {label: grid}, cube))
            else:
                alternatives[label] = {"tested": 0, "centersInRectangle": 0}
    report = {"cubeSource": cube_receipt, "publicMapSources": maps, "cubeCoverage": measure_cube(center, cohorts, cube),
              "earlierAcsNominalFootprintCounts": old_visits, "alternativeAcsCohortCoverage": alternatives,
              "mappedLineFluxUsed": False,
              "scientificClosure": False, "nativeExecutions": 0}
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), *sys.argv[3:])
