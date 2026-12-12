"""Screen a short-exposure cohort on three other ACS exposures."""
from collections import Counter
from contextlib import ExitStack
from hashlib import file_digest
import json
from pathlib import Path
import sys


FILES = {
    "j8f866kfq_flc.fits": "884be6b89a9b843302ca1862609f5aceaf8d2ae2dd7ffe53bdfc9eb0478e6b9a",
    "j8f866khq_flc.fits": "dab5801808c25eee20b1579a3d1932db6858e9761c72b1d95f1fd87a1d7719f7",
    "j9l958p2q_flc.fits": "0bbb96b345924435cd2ad7c51caa6b00b9cb4380ce6870aaf06b24ae258ad904",
    "j9l958p4q_flc.fits": "ddc5be9d7a47bef053d30f4d89f3e9e45527c918cb6f60304046cbfbd322a4a6",
}
PILOT_SHA = "1c1738501d8c24473dc7c91f16319d541b968b97d473f8bb564e7e118b087521"
HELPER_SHA = "1539c0aa0322b8d3fcf04dec1fafb11d9ab42fdd678dc8d34b5c8ec7b68e8de1"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def check(path, expected):
    with path.open("rb") as stream:
        require(file_digest(stream, "sha256").hexdigest() == expected, path.name)


def module(path, pin):
    check(path, pin)
    scope = {"__name__": "pinned_helper", "__file__": str(path)}
    exec(compile(path.read_bytes(), str(path), "exec"), scope)
    return scope


def run(packages, pilot, detector, helper, older, newer):
    sys.path.insert(0, str(packages))
    import astropy
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import WCS, NoConvergence
    from astropy.wcs.utils import wcs_to_celestial_frame

    require((np.__version__, astropy.__version__) == ("2.3.5", "7.2.0"), "dependency versions")
    methods = module(pilot, PILOT_SHA)["load_methods"](detector)
    centroid = module(helper, HELPER_SHA)["centroid"]
    paths = [root / name for root, name in zip((older, older, newer, newer), FILES, strict=True)]
    for path in paths:
        check(path, FILES[path.name])

    def project(wcs, sky):
        try:
            return wcs.all_world2pix(sky, 0, tolerance=1e-6, maxiter=50)
        except NoConvergence as exc:
            best = exc.best_solution.copy()
            for bad in (exc.divergent, exc.slow_conv):
                if bad is not None:
                    best[bad] = np.nan
            return best

    with ExitStack() as stack:
        frames = [stack.enter_context(fits.open(path, mode="readonly", memmap=True)) for path in paths]
        require([f[0].header["PROPOSID"] for f in frames] == [9453, 9453, 10775, 10775], "proposal")
        require(all(f[0].header["FILTER1"] == "F606W" for f in frames), "filter")
        require([f[0].header["EXPTIME"] for f in frames[:2]] == [5, 90], "reference exposure lengths")
        cohort = []
        anchor_sky = []
        celestial_frame = wcs_to_celestial_frame(WCS(frames[0]["SCI", 1].header, frames[0], key="A"))
        for extension in (1, 2):
            sci = frames[0]["SCI", extension]
            dq = frames[0]["DQ", extension].data
            wcs = WCS(sci.header, frames[0], key="A")
            require(celestial_frame.is_equivalent_frame(wcs_to_celestial_frame(wcs)), "reference frame")
            seed = methods["training_detections"](np, sci.data, dq, even_only=False)
            parity = methods["parity"](np, seed)
            anchor_sky.extend(wcs.all_pix2world(seed[~parity], 0))
            cohort.extend((extension, sky) for sky in wcs.all_pix2world(seed[parity], 0))
        require(len(cohort) > 100 and len(anchor_sky) > 100, "short-frame cohort")
        sky = np.asarray([p for _, p in cohort])
        states = []
        fits_by_frame = []
        for frame in frames[1:]:
            states_by_extension = []
            summary_by_extension = []
            for extension in (1, 2):
                sci = frame["SCI", extension]
                dq = frame["DQ", extension].data
                wcs = WCS(sci.header, frame, key="A")
                require(wcs.wcs.name == "IDC_4bb1536oj", "unexpected WCS")
                require(celestial_frame.is_equivalent_frame(wcs_to_celestial_frame(wcs)), "comparison frame")
                predicted = project(wcs, np.asarray(anchor_sky))
                height, width = sci.data.shape
                def support(xy):
                    x, y = xy.T
                    return np.isfinite(xy).all(axis=1) & (x >= 16) & (y >= 16) & (x < width-16) & (y < height-16)
                expected = predicted[support(predicted)]
                measured = methods["training_detections"](np, sci.data, dq, even_only=False, limit=64)
                offset, _ = methods["translation"](np, measured, expected)
                methods["ANCHORS"].clear()
                _, fit = methods["affine"](np, measured, expected, offset)
                anchors = measured[methods["ANCHORS"]]
                coords = project(wcs, sky)
                coords += np.column_stack((np.ones(len(sky)), (coords-2048)/2048)) @ np.asarray(fit["coefficients"])
                on_chip = support(coords)
                outcomes = {}
                for index in np.flatnonzero(on_chip):
                    xy = coords[index]
                    if np.any(np.sum((anchors-xy)**2, axis=1) <= 4):
                        outcomes[int(index)] = "NEAR_TRAINING_ANCHOR"
                        continue
                    _, status = centroid(np, sci.data, dq, xy)
                    outcomes[int(index)] = status or "MEASURED"
                states_by_extension.append(outcomes)
                summary_by_extension.append({"scienceExtver": extension, "fit": fit})
            by_index = []
            for i in range(len(cohort)):
                hits = [rows[i] for rows in states_by_extension if i in rows]
                by_index.append(hits[0] if len(hits) == 1 else "MULTIPLE_CHIPS" if hits else "OUTSIDE")
            states.append(by_index)
            fits_by_frame.append(summary_by_extension)

        matrix = Counter(zip(*states, strict=True))
        totals = Counter()
        for (long, first, second), count in matrix.items():
            if long in ("OUTSIDE", "MULTIPLE_CHIPS"):
                category = "long_no_unique_footprint"
            elif long == "MEASURED":
                category = "long_measured"
            else:
                category = "long_centroid_refused"
            if first in ("OUTSIDE", "MULTIPLE_CHIPS") or second in ("OUTSIDE", "MULTIPLE_CHIPS"):
                outcome = "no_unique_footprint_both_2006"
            else:
                outcome = f"centroids_in_{int(first == 'MEASURED') + int(second == 'MEASURED')}_of_2"
            totals[category, outcome] += count
        return {
            "schema": "BKL046_NGC6341_SHORT_ONLY_COHORT_V1",
            "candidateDefinition": "5 s 2002 detections in odd 512 px tiles; up to 12 per tile",
            "registration": "5 s detections in even tiles only; all other frames fit separately; reject tests within 2 px of a retained target anchor",
            "candidateCount": len(cohort),
            "shortAnchorCount": len(anchor_sky),
            "frameSha256": FILES,
            "frameExposureSeconds": [f[0].header["EXPTIME"] for f in frames],
            "fits": fits_by_frame,
            "outcomes": [{"long2002": a, "first2006": b, "second2006": c, "count": n}
                         for (a, b, c), n in sorted(matrix.items())],
            "aggregated": [{"long2002": a, "coverage2006": b, "count": n}
                           for (a, b), n in sorted(totals.items())],
            "absoluteCrossEpochIdentityVerified": False,
            "apertureFluxMeasured": False,
            "nativeExecutions": 0,
            "scientificClosures": 0,
        }


if __name__ == "__main__":
    *inputs, output = map(Path, sys.argv[1:])
    result = run(*inputs)
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")
