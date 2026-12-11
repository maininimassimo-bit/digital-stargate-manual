"""Verify chip coverage and DQ for the GO9433 visit A8 one-second exposure."""

from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys


root = Path(__file__).resolve().parent
candidate = "j6mfa8v8q_flt.fits"
pin = "3fab4b2901177e6072c656d534f8f5c68677e5b102c3823a84739dc80118399f"


def main(path, runtime, output):
    sys.path.insert(0, str(runtime))
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import WCS

    raw = (root / "coordinate-0.json").read_bytes()
    if raw != (root / "coordinate-1.json").read_bytes():
        raise ValueError("Reference projections differ")
    with path.open("rb") as file:
        if file_digest(file, "sha256").hexdigest() != pin:
            raise ValueError("Candidate bytes differ")
    rows = json.loads(raw)
    with fits.open(path, memmap=False) as hdus:
        header = hdus[0].header
        if (header["ROOTNAME"], header["EXPTIME"], header["FILTER1"], header["FILTER2"], header["PROPOSID"]) != (
                "j6mfa8v8q", 1.0, "F606W", "CLEAR2L", 9433):
            raise ValueError("Candidate header differs")
        for row in rows:
            row["chips"] = []
            world = np.array(row["positionsDegrees"])
            for version in (1, 2):
                science = hdus["SCI", version].header
                flags = hdus["DQ", version].data
                pixels = WCS(science, hdus).all_world2pix(world, 0, quiet=True, maxiter=40, tolerance=1e-6)
                if not np.isfinite(pixels).all():
                    raise ValueError("Nonfinite candidate projection")
                rounded = np.rint(pixels).astype(int)
                x, y = rounded.T
                ny, nx = flags.shape
                inside = (x >= 0) & (x < nx) & (y >= 0) & (y < ny)
                full = (x >= 3) & (x < nx-3) & (y >= 3) & (y < ny-3)
                neighbourhood = []
                for px, py in rounded[full]:
                    neighbourhood.append(int(np.count_nonzero(flags[py-3:py+4, px-3:px+4] & 256)))
                row["chips"].append({"chip": science["CCDCHIP"], "insidePoints": int(inside.sum()),
                                     "directFlags": flags[y[inside], x[inside]].tolist(),
                                     "withinThreeSaturatedPixelCounts": neighbourhood})
    report = {"schema": "BKL046_GO9433_A8_ONE_SECOND_GEOMETRY_V1", "fits": candidate, "fitsSha256": pin,
              "observatory": "HST", "programme": 9433, "visit": "A8", "exposureSeconds": 1,
              "filter": "F606W", "coordinatesSha256": sha256(raw).hexdigest(),
              "registeredToIndependentStars": False, "nativeExecutions": 0, "scientificClosures": 0,
              "rows": rows}
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(report, file, sort_keys=True, indent=2, allow_nan=False)
        file.write("\n")
    for row in rows:
        print(row["ordinal"], row["chips"])


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
