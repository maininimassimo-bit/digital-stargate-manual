from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import runpy
import sys

PHASE_CODE = "1d993c78529cc7c7fe9bf7293ba9af1b9bfe774cf506a17606fd8034118e3324"
PHASE_REPORT = "be5af700ff21291cbdf34af38f3e13c86488c69f4d130357689cf7c6eed07380"
ZTF_CODE = "c687688c8bbf398da34451119b29a8a247d67018a9d2630042bf8025497e164f"


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Unexpected digest for {path.name}")
    return raw


def wfc_sigma(q, group, sky, np):
    chip = int(group["instrumentRegion"][-1])
    fits, WCS = q["fits"], q["WCS"]
    estimates = []
    for ref in group["frames"]:
        with fits.open(q["wf_files"][ref], memmap=False) as ff:
            sci, = [hdu for hdu in ff if hdu.name == "SCI" and hdu.header["CCDCHIP"] == chip]
            err = ff["ERR", sci.ver]
            if sci.header["BUNIT"] != "ELECTRONS" or err.header["BUNIT"] != "ELECTRONS":
                raise ValueError("Unexpected visit signal/uncertainty units")
            coords = np.rint(WCS(sci.header, fobj=ff).celestial.world_to_pixel_values(*sky)).astype(int)
            pix = err.data[coords[1], coords[0]].astype(float)
            estimates.append(pix * float(sci.header["PHOTFLAM"]) / float(ff[0].header["EXPTIME"]))
    return np.column_stack(estimates)


def ratio(np, phases, sigma):
    aliases = np.array([[0, 0], [1, 0], [0, 1], [1, 1]])
    design = np.exp(2j * np.pi * (phases @ aliases.T))
    singular = np.linalg.svd(design / sigma[..., None], compute_uv=False)
    return singular[..., -1] / singular[..., 0]


def describe(np, values):
    return dict(median=float(np.median(values)), minimum=float(np.min(values)),
                aboveThreshold=int(np.count_nonzero(values >= .10)))


def main(wfc, ztf, phase_folder):
    code = phase_folder / "fasi.py"
    pinned(code, PHASE_CODE)
    prior = json.loads(pinned(phase_folder / "riscontro.json", PHASE_REPORT))
    sys.argv[1:] = [str(wfc), str(ztf)]
    captured = StringIO()
    with redirect_stdout(captured):
        q = runpy.run_path(str(code))
    if json.loads(captured.getvalue()) != prior:
        raise ValueError("Previous unweighted geometry did not replay")
    np = q["np"]
    zcode = ztf / "orion.py"
    pinned(zcode, ZTF_CODE)
    sys.argv[1:] = [str(ztf)]
    zops = runpy.run_path(str(zcode))
    results = []
    for group in prior["groups"]:
        positions = group["positions"]
        phase = np.array([row["phaseOffsets"] for row in positions])
        frames = group["frames"]
        grid = np.array([row["pixel"] for row in positions])
        if group["instrumentRegion"].startswith("WFC3"):
            chip = int(group["instrumentRegion"][-1])
            initial, _ = q["wfc_frame"](frames[0], chip)
            sigma = wfc_sigma(q, group, initial.pixel_to_world_values(*grid.T), np)
        else:
            visits = [zops["visit"](ref) for ref in frames]
            zp = visits[0]["zpMag"]
            sigma = np.broadcast_to(np.array([v["sigmaPixDn"] * 10**((zp - v["zpMag"]) / 2.5)
                                             for v in visits]), phase.shape[:2]).copy()
        if not (np.isfinite(sigma).all() and np.all(sigma > 0) and len(positions) == group["allFramesUnflagged"]):
            raise ValueError("Invalid or changed common sample")
        sigma /= np.median(sigma, axis=1)[:, None]
        exact = ratio(np, phase, sigma)
        unweighted = np.array([row["singularRatio"] for row in positions])
        ideal = ratio(np, np.broadcast_to(q["ideal"], phase.shape), sigma)
        repeated = ratio(np, np.broadcast_to(q["repeated"], phase.shape), sigma)
        if max(repeated) > 1e-12:
            raise ValueError("Repeated phase negative control")
        stress = {}
        for r in (.05, .1):
            worst = np.min(ratio(np, phase[:, None] + r * q["perturb"][None, :], sigma[:, None, :]), axis=1)
            stress[str(r)] = describe(np, worst)
        results.append(dict(region=group["instrumentRegion"], positions=len(positions),
                            equal=describe(np, unweighted), weighted=describe(np, exact),
                            weightedIdeal=describe(np, ideal), weightedStress=stress,
                            crossingUp=int(np.count_nonzero((unweighted < .1) & (exact >= .1))),
                            crossingDown=int(np.count_nonzero((unweighted >= .1) & (exact < .1))),
                            points=[dict(pixel=point.tolist(), sigmaRelative=weights.tolist(),
                                         unweighted=float(a), weighted=float(b))
                                    for point, weights, a, b in zip(grid, sigma, unweighted, exact, strict=True)]))
    return dict(schema="BKL046_WFC3_ZTF_NATIVE_PHASE_WEIGHTED_GEOMETRY_V1", phaseReplayed=True,
                groups=results, priorGeometrySha256=PHASE_REPORT, nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    print(json.dumps(main(*(Path(p) for p in sys.argv[1:])), indent=2, sort_keys=True, allow_nan=False))