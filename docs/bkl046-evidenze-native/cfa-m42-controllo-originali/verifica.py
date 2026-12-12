"""Check the Bayer planes and calibration labels of the bounded M42 originals."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import json
import os
import sys

root, decoder, dependencies, vc = map(Path, sys.argv[1:])
wheel = decoder / "rawpy-0.25.1-cp312-cp312-win_amd64.whl"
wheel_pin = "fb91f8fb21b56037ecc3c062ce2de4d97fdc7d4ecb1d2738280461d74c593562"
if sha256(wheel.read_bytes()).hexdigest() != wheel_pin:
    raise ValueError("Decoder wheel changed")
packages = decoder / "rawpy-wheel"
with ZipFile(wheel) as archive:
    for name in archive.namelist():
        if name.startswith("rawpy/") and not name.endswith("/"):
            if archive.read(name) != (packages / name).read_bytes():
                raise ValueError(f"Unpinned decoder member: {name}")
dlls = [os.add_dll_directory(str(path)) for path in (packages / "rawpy", vc)]
sys.path[:0] = [str(packages), str(dependencies)]
import numpy as np
import rawpy

manifest = (root / "acquisizione.json").read_bytes()
rows = json.loads(manifest)["originals"]
counts = Counter()
geometries = Counter()
by_hash = defaultdict(list)
levels = defaultdict(list)
for row in rows:
    file = root / row["name"]
    data = file.read_bytes()
    if len(data) != row["bytes"] or sha256(data).hexdigest() != row["sha256"]:
        raise ValueError(f"Original changed: {file.name}")
    group = row["member"].split("/")[-2]
    counts[(group, row["iso"], row["exposureFraction"])] += 1
    by_hash[row["sha256"]].append(row["member"])
    with rawpy.imread(str(file)) as raw:
        visible = raw.raw_image_visible
        colors = raw.raw_colors_visible
        pattern = colors[:2, :2].copy()
        if any(np.any(colors[r::2, c::2] != pattern[r, c])
               for r in range(2) for c in range(2)):
            raise ValueError(f"Unexpected Bayer phase: {file.name}")
        phase = "".join(chr(raw.color_desc[int(index)]) for index in pattern.flat)
        geometries[(*visible.shape, phase, raw.sizes.flip)] += 1
        levels[group].append({
            "name": file.name,
            "phaseMedians": [float(np.median(visible[r::2, c::2])) for r in range(2) for c in range(2)],
            "whiteLevel": int(raw.white_level),
            "blackByChannel": [int(v) for v in raw.black_level_per_channel],
        })

report = {
    "schema": "BKL046_M42_THIRD_CFA_FIELD_RAW_INSPECTION_V1",
    "manifestSha256": sha256(manifest).hexdigest(),
    "decoderWheelSha256": wheel_pin,
    "decoderVersion": rawpy.__version__,
    "libRaw": rawpy.libraw_version,
    "numpy": np.__version__,
    "rawOriginalsVerified": len(rows),
    "captures": [dict(group=g, iso=i, exposure=t, frames=n) for (g,i,t),n in sorted(counts.items())],
    "visibleGeometry": [dict(rows=r, columns=c, phase=p, orientation=f, frames=n)
                        for (r,c,p,f),n in sorted(geometries.items())],
    "duplicateOriginalBytes": [names for names in by_hash.values() if len(names) > 1],
    "rawLevels": levels,
    "matchedBiasAndFlatDarkAvailable": False,
    "scientificClosures": 0,
    "nativePixInsightRuns": 0,
}
with (root / "riscontro-raw.json").open("x", encoding="utf-8", newline="\n") as out:
    print(json.dumps(report, indent=2, sort_keys=True), file=out)
print(json.dumps({key: value for key, value in report.items() if key != "rawLevels"}))