"""Compare header DECam g/r zero points with Gaia XP synthetic AB magnitudes."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

ROOT = Path(__file__).parent
sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
import numpy as np
from astropy.io import fits
from astropy.io.votable import parse_single_table

G = Path("O:/BKL046-DECam-coppie-g-r-FITS-v324")
R = Path("U:/coordinatore-r4-bkl046/BKL046-DECam-90s-FITS-v1")
XP = Path("O:/BKL046-DECam-XP-esterno-v294")
GRID = np.arange(336., 1021., 2.)
KEYS = ("MAGZERO", "MAGZPT", "EXPTIME", "BUNIT", "PHOTFLAG", "PHOTREF", "EXPNUM")


def raw(path, pin):
    value = Path(path).read_bytes()
    if sha256(value).hexdigest() != pin:
        raise ValueError(f"Pin differs: {path}")
    return value


def data(path, pin):
    return json.loads(raw(path, pin))


def response(plan, runner):
    rows = np.loadtxt(BytesIO(raw("O:/BKL046-MARS-DECam-banda-r-v1/scidoc0434.txt", plan["band"])))
    wave = rows[:, 0] / 10
    atm = rows[:, 6]
    if not (np.all(np.diff(wave) > 0) and np.all(atm > 0) and np.all(atm <= 1)):
        raise ValueError("Invalid atmosphere curve")
    nodes, gauss = np.polynomial.legendre.leggauss(8)
    width = np.diff(wave)[:, None] / 2
    x = wave[:-1, None] + width * (1 + nodes)
    # F_lambda, per nm, for a flat 3631 Jy spectrum.
    ab_flam = 3631e-26 * 299792458. * 1e9 / x**2
    out = {}
    for method in ("reference", "instrumentOnly"):
        out[method] = {}
        for band, col in (("g", 1), ("r", 2)):
            curve = rows[:, col] if method == "reference" else rows[:, col] / atm
            if (curve < 0).any() or curve[0] != 0 or curve[-1] != 0:
                raise ValueError(f"Unsupported response: {method} {band}")
            if np.any(curve[(wave < GRID[0]) | (wave > GRID[-1])] != 0):
                raise ValueError("Nonzero response outside XP grid")
            weights = runner["design_weights"]([(wave, curve)], GRID, 8)
            sampled = np.interp(x, wave, curve)
            ab_integral = float(np.sum(width*gauss*x*sampled*ab_flam))
            if ab_integral <= 0:
                raise ValueError("Invalid AB denominator")
            out[method][band] = (weights, ab_integral)
    return out


def synthesize(plan, xp, runner, weights):
    solution, model = runner["basis_model"](Path("O:/BKL046-v571-ripristino-da-staging-v1/v571-reconstructed.zip"),
                        {"archiveSha256":plan["capsule"], "modelSha256":plan["model"]}, len(GRID))
    sources = {}
    for row in xp:
        projs = {}
        for arm, basis in (("bp", 56), ("rp", 57)):
            design, merge = model[arm]
            if int(row[f"{arm}_basis_function_id"]) != basis or int(row[f"{arm}_n_parameters"]) != 55:
                raise ValueError("Unexpected XP basis")
            coeff, sigma, packed = (np.array(row[f"{arm}_{f}"], dtype=float) for f in
                                    ("coefficients", "coefficient_errors", "coefficient_correlations"))
            i, j = np.tril_indices(55, -1)
            corr = np.eye(55)
            corr[i,j] = corr[j,i] = packed
            if np.linalg.eigvalsh(corr)[0] <= 0:
                raise ValueError("Invalid correlation matrix")
            projs[arm] = (merge[:, None] * design, coeff, corr * np.outer(sigma, sigma))
        values = {}
        for name, response_set in weights.items():
            arrays = {arm:{b: w @ des for b, (w, _) in response_set.items()}
                      for arm, (des, _, _) in projs.items()}
            flux = {b:sum(arrays[arm][b] @ coeff for arm, (_, coeff, _) in projs.items()) for b in "gr"}
            if any(not np.isfinite(v) or v <= 0 for v in flux.values()):
                raise ValueError("Invalid flux")
            ab = {b:float(-2.5*np.log10(flux[b]/response_set[b][1])) for b in "gr"}
            uncertainty = []
            for arm, (_, _, cov) in projs.items():
                grad = -2.5/np.log(10) * (arrays[arm]["g"]/flux["g"] - arrays[arm]["r"]/flux["r"])
                uncertainty.append(float(np.sqrt(grad @ cov @ grad)))
            values[name] = dict(ab=ab, color=ab["g"]-ab["r"],
                                xpColorSigmaIndependent=float(np.hypot(*uncertainty)),
                                xpColorSigmaUpperUnknownCross=sum(uncertainty))
        sid = str(int(row["source_id"]))
        if sid in sources:
            raise ValueError("Duplicate XP source")
        sources[sid] = values
    return solution, sources


def header(root, ticket, detector):
    contents = raw(root / ticket["file"], ticket["sha256"])
    with fits.HDUList.fromstring(contents) as h:
        if h[detector].name != detector:
            raise ValueError("Detector missing")
        prime = h[0].header
        values = {k: prime.get(k) for k in KEYS}
        error = values["MAGZERO"] - values["MAGZPT"] - 2.5*np.log10(values["EXPTIME"])
        values["magnitudeIdentityError"] = float(error)
        if abs(error) > .002:
            raise ValueError("Header zero-point convention mismatch")
    return values


def metrics(values):
    if not values:
        return None
    return dict(n=len(values), median=float(np.median(values)),
                rmse=float(np.sqrt(np.mean(np.square(values)))),
                maxAbs=float(np.max(np.abs(values))))


def main():
    plan = data(ROOT / "protocollo.json", sys.argv[1])
    v325 = data("O:/BKL046-DECam-cromatico-g-r-v325/riscontro.json", plan["v325"])
    coverage = data(XP / "riscontro.json", plan["coverage"])
    xp = parse_single_table(BytesIO(raw(XP / "coefficienti.vot", plan["xp"]))).to_table(use_names_over_ids=True)
    spec = {str(int(row["source_id"])) for row in xp}
    if spec != set(coverage["fields"]["NGC1291"]["continuousIds"]) or len(spec) != 6:
        raise ValueError("Frozen cohort differs")
    path = "O:/BKL046-GaiaXP-ACS-covarianza-standard-v1/verifica.py"
    runner = {"__name__":"pinned_helpers"}
    exec(compile(raw(path, plan["runner"]), path, "exec"), runner)
    solution, synthetic = synthesize(plan, xp, runner, response(plan, runner))
    g = data(G / "acquisizione.json", plan["gAcq"])
    r = data(R / "acquisizione-parziale.json", plan["rAcq"])["visits"]
    results = []
    for pair in v325["pairs"]:
        meta = {b:header(root, tickets[pair[b]]["sci"], pair["ccd"])
                for b, root, tickets in (("g", G, g), ("r", R, r))}
        stars = {}
        for s in pair["stars"]:
            sid = s["sourceId"]
            if sid not in synthetic:
                continue
            measured = {b:s["estimators"][b]["fixed-0"]["instrumentalMag5"]+meta[b]["MAGZERO"]
                        for b in "gr"}
            errors = {}
            for method, expect in synthetic[sid].items():
                e = {b:measured[b]-expect["ab"][b] for b in "gr"}
                e["color"] = e["g"]-e["r"]
                errors[method] = e
            stars[sid] = dict(measured=measured, errors=errors)
        counts = {method:{q:metrics([v["errors"][method][q] for v in stars.values()]) for q in ("g","r","color")}
                  for method in ("reference","instrumentOnly")}
        results.append(dict(field=pair["field"], ccd=pair["ccd"], header=meta, stats=counts, stars=stars))
    report = dict(schema="BKL046_DECAM_XP_GR_HEADER_ZEROPOINT_RESULT_V1", planSha256=sys.argv[1],
                  modelSolutionId=int(solution), pairs=results, synthetic=synthetic,
                  targetZeroPointFit=False, absoluteCalibrationQualified=False, scientificClosures=0)
    payload = (json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    with Path(sys.argv[2]).open("xb") as f:
        f.write(payload)
    print(sha256(payload).hexdigest())


if __name__ == "__main__":
    main()

