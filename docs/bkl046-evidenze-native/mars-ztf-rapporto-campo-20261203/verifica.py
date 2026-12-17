from hashlib import file_digest, sha256
import json
from pathlib import Path
from struct import unpack
import sys
from xml.etree import ElementTree as ET

CHECKER = "258fe4a1f03f03cbd83b1b8da2d0a3657c9a5e4e082818d4e55d1e074bfe4688"
GRID = "8887c57d451aeffede81b4babeb3d59383d13eb33d3ab56e38c95e90dd437a8d"
ACQUISITION = "c3cc5bb7e3c76861f02f5400321e52f8c02f48e3d810bf945cceaf9dc1da3c9c"
METADATA = "3a23f74b07ae9b2abe7e0eb4846771a5f8a6bd0dd5d101cae4bca1287ed45728"


def require(condition, label):
    if not condition:
        raise ValueError(label)


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def scope(path, pin):
    content = path.read_bytes()
    require(sha256(content).hexdigest() == pin, str(path))
    environment = {"__name__": "pinned_geometric_screen"}
    exec(compile(content, str(path), "exec"), environment)
    return environment


def field_estimates(matrix, size, np):
    scale = np.linalg.norm(matrix, axis=0)
    return min(size) * np.array([np.sqrt(abs(np.linalg.det(matrix))), *scale])


def main(checker, grid, catalog, acquisition, inputs, deps, protocol, output):
    sys.path.insert(0, str(deps))
    settings = json.loads(protocol.read_bytes())
    original = scope(checker, CHECKER)
    geometric = scope(grid, GRID)
    fits, WCS, np = (original[name] for name in ("fits", "WCS", "np"))
    require(digest(acquisition) == ACQUISITION, "acquisition")
    pins = json.loads(acquisition.read_bytes())
    require(digest(catalog) == original["CATALOG_PIN"], "catalog")
    with catalog.open("rb") as stream:
        magic, length, reserved = unpack("<8sII", stream.read(16))
        require(magic == b"MARS0100" and reserved == 0 and 0 < length < 4_194_304, "header")
        metadata = stream.read(length)
    require(sha256(metadata).hexdigest() == METADATA, "catalog metadata")
    ns = original["NS"]
    groups = {group.attrib["filter"]: group.findall("m:Image", ns)
              for group in ET.fromstring(metadata).findall("m:Group", ns)}
    require({band: len(rows) for band, rows in groups.items()} == geometric["BANDS"], "bands")
    geometry = {
        band: [(row.attrib["uuid"], original["tile_geometry"](row)) for row in rows]
        for band, rows in groups.items()
    }
    side = settings["gridSide"]
    fields = {}
    for field in settings["fields"]:
        image = inputs / (field + "-sci.fits")
        expected = pins[field]["science"]
        require(image.stat().st_size == expected["byteLength"] and
                digest(image) == expected["sha256"], field)
        header = fits.getheader(image)
        shape = (header["NAXIS1"], header["NAXIS2"])
        wcs = WCS(header, naxis=2)
        x, y = np.meshgrid(*(np.linspace(-0.5, n - 0.5, side) for n in shape))
        sky = wcs.pixel_to_world(x.ravel(), y.ravel()).icrs
        target = field_estimates(wcs.pixel_scale_matrix, shape, np)
        bands = {}
        for band, tiles in geometry.items():
            covered = np.zeros(side * side, dtype=bool)
            eligible = []
            for uuid, tile in tiles:
                mask, margin = geometric["grid_stats"](sky, tile, np)
                covered |= mask
                if not mask.all():
                    continue
                reference = field_estimates(tile[2], tile[3], np)
                nominal = float(reference[0] / target[0])
                extremes = [float(reference[1:].min() / target[1:].max()),
                            float(reference[1:].max() / target[1:].min())]
                eligible.append({"uuid": uuid, "minimumMarginPx": float(margin.min()),
                                 "determinantRatio": nominal, "axisRatioBounds": extremes,
                                 "withinScreen": bool(margin.min() >= settings["marginPixel"] and
                                                      6 / 1.05 <= nominal <= 60 / 0.95 and
                                                      6 / 1.05 <= extremes[0] <= extremes[1] <= 60 / 0.95)})
            bands[band] = {"coveredGridPoints": int(covered.sum()), "fullTiles": eligible}
        fields[field] = {"shape": shape, "fitsSha256": expected["sha256"],
                         "shortSideDegrees": target.tolist(), "bands": bands}
    require(sum(row["withinScreen"] for row in fields["Orion"]["bands"]["R"]["fullTiles"]) == 2,
            "Orion red regression")
    require(fields["M20"]["bands"]["R"]["coveredGridPoints"] == 0, "M20 red regression")
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump({"protocolSha256": digest(protocol), "catalogSha256": original["CATALOG_PIN"],
                   "gridSamples": side ** 2, "fields": fields, "nativeExecutions": 0,
                   "scientificClosures": 0}, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
