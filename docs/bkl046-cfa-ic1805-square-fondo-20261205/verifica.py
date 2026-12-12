"""Apply the M42 aperture and sky sensitivity analysis to held IC 1805 stars."""
from hashlib import file_digest, sha256
from io import BytesIO
import json
import os
from pathlib import Path
import runpy
import sys
from zipfile import ZipFile

PINS = {
    "capture": ("BKL046-CFA-IC1805-v1", "582a3adcdeb5509b4c4e9434b252726cf0473c86fdd6da272a69aa4358bc705f"),
    "stars": ("BKL046-CFA-IC1805-stelle-v1", "eb36f255976fbef04ea8dd3acc20201153f20bec4dff1b3fe80c723e8d7768ae"),
    "green": ("BKL046-CFA-IC1805-verdi-v1", "a7d0c4d58cb59d6898aa597e3faf94cbbc40b94871dcb41f8f54028586d812a9"),
    "support": ("BKL046-CFA-IC1805-copertura-v1", "e3d06b80ec65272d117e251c43d212c8eae01740c121d98472edd3cbba208c5b"),
    "split": ("BKL046-CFA-IC1805-risoluzione-v1", "b0a7b9c3ffdd72d8127c6d741243791275083ccc0d811885a1711c90b96c76e4"),
}
ROOT = Path(__file__).parent.parent
FLUX_PIN = "4e2327d3037e59dcad5c110547b3421afc7746e375853a21c3a17aac4f228f56"
SKY_PIN = "b129d943c1960f149b8662869366fdf98d9bb836aeb9fe7ca36840379f37f7f2"


def pinned(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Pin differs for {path}")
    return data


def main():
    source, packages, runtime, vc, output = map(Path, sys.argv[1:])
    flux = ROOT / "BKL046-CFA-M42-Square-flusso-appaiato-20261205/verifica.py"
    sky = ROOT / "BKL046-CFA-M42-Square-fondo-20261205/verifica.py"
    pinned(flux, FLUX_PIN)
    pinned(sky, SKY_PIN)
    methods = runpy.run_path(str(flux))
    compare = runpy.run_path(str(sky))["compare"]
    geometry = methods["MASKED"]
    pinned(geometry, methods["MASKED_PIN"])
    kernel = runpy.run_path(str(geometry))
    capture, stars, green, support, split = (
        json.loads(pinned(source / relative / "riscontro.json", digest)) for relative, digest in PINS.values()
    )
    wheel = packages / "rawpy-0.25.1-cp312-cp312-win_amd64.whl"
    pinned(wheel, kernel["PINS"]["decoder"])
    installed = packages / "packages"
    with ZipFile(wheel) as archive:
        for name in archive.namelist():
            if name.startswith("rawpy/") and not name.endswith("/") and archive.read(name) != (installed / name).read_bytes():
                raise ValueError("Decoder member differs")
    handles = [os.add_dll_directory(str(d)) for d in (installed / "rawpy", vc)]
    sys.path[:0] = [str(installed), str(runtime)]
    import numpy as np
    import rawpy
    target = source / PINS["capture"][0] / "HeartNebula.zip"
    with target.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != "4a0c4142d8d0e7b056ec9b46046eec78fe6fc149aabf3c028923f81d6851f0a0":
            raise ValueError("IC 1805 archive pin differs")
    ids = list(split["testStars"])
    if len(set(ids)) != len(ids) or set(ids) & set(split["trainingStars"]):
        raise ValueError("Held cohort differs")
    positions = 2*np.asarray(stars["referenceCoordinatesBinned"])+.5
    support_by_id = {row["referenceOrdinal"]: row for row in support["rows"]}
    slots = {key: i for i, key in enumerate(ids)}
    seen = {key: [0, 0] for key in ids}
    light_rows = capture["inputs"]["lights"][1:]
    dark_rows = capture["inputs"]["darks"]
    if len(light_rows) != 38 or len(dark_rows) != 17:
        raise ValueError("RAW cohort size differs")

    def read_image(archive, row):
        if (row["iso"], row["secondsNumerator"], row["secondsDenominator"]) != (800, 60, 1):
            raise ValueError("Exposure differs")
        payload = archive.read(row["member"])
        if sha256(payload).hexdigest() != row["sha256"]:
            raise ValueError("RAW member differs")
        return rawpy.imread(BytesIO(payload))

    offsets = np.arange(-79, 80, 2, dtype=float)*.25
    x, y = np.meshgrid(offsets, offsets)
    x, y = x.ravel(), y.ravel()
    dist2 = x*x + y*y
    totals = {width: [np.zeros((len(ids), 3, len(x))), np.zeros((len(ids), 3, len(x)))] for width in (.7, 1.0)}
    used = 0
    with ZipFile(target) as archive:
        darks = np.empty((17, 2602, 3908), dtype=np.uint16)
        for i, row in enumerate(dark_rows):
            with read_image(archive, row) as image:
                darks[i] = image.raw_image_visible
        dark = np.empty((2602, 3908), dtype=np.float32)
        for start in range(0, 2602, 32):
            dark[start:start+32] = np.median(darks[:, start:start+32, :], axis=0)
        del darks
        for i, (row, registration) in enumerate(zip(light_rows, green["rows"], strict=True)):
            if row["member"] != registration["member"]:
                raise ValueError("Frame order differs")
            half = i % 2
            group = []
            for key in registration["testOrdinals"]:
                if key in slots:
                    count = seen[key][half]
                    shift = support_by_id[key]["shiftsByHalf"][half][count]
                    group.append((slots[key], positions[key]+shift))
                    seen[key][half] += 1
            if not group:
                continue
            used += 1
            with read_image(archive, row) as image:
                raw, indices = image.raw_image_visible, image.raw_colors_visible[:2, :2]
                if raw.shape != (2602, 3908) or "".join(chr(image.color_desc[int(j)]) for j in indices.flat) != "RGGB":
                    raise ValueError("Image layout differs")
                black = np.asarray(image.black_level_per_channel)[indices]
                for start in range(0, len(group), 4):
                    selected = group[start:start+4]
                    chosen = [slot for slot, xy in selected]
                    coords = np.asarray([xy for slot, xy in selected])
                    for width, (flux_sum, weight) in totals.items():
                        dw, df = methods["accumulate"](np, kernel["axis"], coords, raw, dark, black,
                                                       int(image.white_level), width, x, y)
                        flux_sum[chosen] += df
                        weight[chosen] += dw
    if any(seen[key] != support_by_id[key]["matchedPerHalf"] for key in ids):
        raise ValueError("Held registration associations differ")
    results = compare(np, totals[.7], totals[1.0], dist2 <= 49, None, np.ones(len(ids), dtype=bool))
    report = {"schema": "BKL046_IC1805_SQUARE_SKY_SENSITIVITY_V1", "heldSources": len(ids),
              "usableFrames": used, "darkFrames": len(dark_rows), "inputPins": {k:v[1] for k,v in PINS.items()},
              "results": results, "flatApplied": False, "scientificClosures": 0}
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, sort_keys=True, indent=2, allow_nan=False)
        f.write("\n")
    for handle in handles:
        handle.close()


if __name__ == "__main__":
    main()