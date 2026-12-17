from contextlib import ExitStack
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys


HERE = Path(__file__).parent
ACQUISITION = "6a609719a557da483ca848cb3a49e300a487b55e2361a8c8dd071ebdf18acd2a"
GEOMETRY = "78ec899d9374229d27d1751005b90c1f98fdbfe06a370800306a82118a60d77d"
TARGET = Path(r"U:\coordinatore-r4-bkl046\BKL046-DECam-NGC7793-FITS-v437")
CCDS = ("N4", "N12", "S4", "S12")


def main(destination):
    raw = (HERE / "acquisizione.json").read_bytes()
    assert sha256(raw).hexdigest() == ACQUISITION
    sources = json.loads(raw)["files"]
    helper = HERE.parent / "BKL046-DECam-NGC1365-SkyMapper-v405/verifica.py"
    source = helper.read_bytes()
    assert sha256(source).hexdigest() == GEOMETRY
    lib = {"__file__": str(helper), "__name__": "pinned_geometry"}
    exec(compile(source, str(helper), "exec"), lib)
    np, fits, geometry = (lib[key] for key in ("np", "fits", "geometry"))
    with ExitStack() as stack:
        frames = {}
        for role, item in sources.items():
            path = TARGET / item["file"]
            with path.open("rb") as file:
                assert file_digest(file, "sha256").hexdigest() == item["sha256"]
            frames[role] = stack.enter_context(fits.open(path, lazy_load_hdus=False, memmap=True))
        result = {}
        for ccd in CCDS:
            try:
                first, second = [geometry(frames[b+"-sci"][ccd].header)[2:] for b in ("g", "r")]
            except AssertionError:
                result[ccd] = {"qualified": False, "reason": "FROZEN_BOUNDING_BOX_NOT_VALID"}
                continue
            lo, hi = np.maximum(first[0], second[0]), np.minimum(first[1], second[1])
            fraction = float(np.prod(np.maximum(hi-lo, 0))) / min(float(np.prod(b-a)) for a, b in (first, second))
            result[ccd] = {"fraction": fraction, "intersection": [lo.tolist(), hi.tolist()],
                           "qualified": fraction >= .5}
    output = {"schema": "BKL046_DECAM_PROSPECTIVE_GEOMETRY_V1", "field": "NGC7793",
              "filesVerified": len(frames), "acquisitionSha256": ACQUISITION, "detectors": result,
              "allQualified": all(row["qualified"] for row in result.values()), "pixelValuesEvaluated": False,
              "scientificClosures": 0}
    with Path(destination).open("x", encoding="utf-8", newline="\n") as file:
        json.dump(output, file, sort_keys=True, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main(sys.argv[1])

