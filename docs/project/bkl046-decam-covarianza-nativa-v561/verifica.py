from hashlib import sha256
import json
from pathlib import Path

here = Path(__file__).parent
base = here.parent / "BKL046-DECam-S12-trasferimento-fondo-v558"
plan_bytes = (here / "protocollo.json").read_bytes()
plan = json.loads(plan_bytes)


def read(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


name = base / "verifica.py"
code = read(name, plan["blankCodeSha256"]).decode()
read(base / "protocollo.json", plan["blankPlanSha256"])
prefix, marker, _ = code.partition("\nrows = []\n")
if not marker:
    raise ValueError("Missing blank aperture driver boundary")
s = {"__file__": str(name)}
exec(compile(prefix, str(name), "exec"), s)
np, cfg, scale = s["np"], s["cfg"], s["scale"]
aperture, pixels = s["aperture"], s["pixels"]
load = s["namespace"]["load"]
radii = cfg["radii"]
tile_size = plan["tileSide"]
lag = max(plan["lagRadii"])
lagv = np.arange(-lag, lag+1)
oy, ox = np.indices((tile_size, tile_size), dtype=np.float64)
design = np.stack((np.ones_like(ox), (ox-ox.mean())/tile_size, (oy-oy.mean())/tile_size), axis=-1)
margin, stripe = cfg["centralMargin"], cfg["splitStripeRows"]
fft_size = 128
if tile_size + lag > fft_size or cfg["annulus"][1]*2 + 1 + lag > fft_size:
    raise ValueError("FFT padding is insufficient for the requested linear lags")


def autocorrelation(matrix):
    freq = np.fft.rfft2(matrix, s=(fft_size, fft_size))
    power = freq.real**2 + freq.imag**2
    return np.fft.irfft2(power, s=(fft_size, fft_size))[np.ix_(lagv, lagv)]


def fit_kernel(frame):
    h, w = frame["sci"].shape
    summed = np.zeros((2*lag+1, 2*lag+1))
    count, valid_count = 0, 0
    for y in range(margin, h-margin-tile_size+1, tile_size):
        if y//stripe % 2:
            continue
        if y//stripe != (y+tile_size-1)//stripe:
            raise ValueError("Training tile crosses a stripe")
        for x in range(margin, w-margin-tile_size+1, tile_size):
            cut = (slice(y, y+tile_size), slice(x, x+tile_size))
            image, dq, weight = (frame[key][cut] for key in ("sci", "dq", "weight"))
            keep = np.isfinite(image) & (dq == 0) & np.isfinite(weight) & (weight > 0)
            for _ in range(2):
                if keep.mean() < .9:
                    break
                beta = np.linalg.lstsq(design[keep], image[keep], rcond=None)[0]
                residual = image - design @ beta
                pool = residual[keep]
                spread = scale(pool)
                if spread <= 0 or not np.isfinite(spread):
                    break
                keep &= np.abs(residual - np.median(pool)) <= 5*spread
            else:
                if keep.mean() < .9:
                    continue
                z = np.zeros_like(image)
                z[keep] = (residual[keep]-np.mean(residual[keep])) * np.sqrt(weight[keep])
                summed += autocorrelation(z)
                count += 1
                valid_count += int(keep.sum())
    if not valid_count:
        raise ValueError("No usable covariance tiles")
    gamma = summed / valid_count
    # The separable Bartlett window preserves positive semidefiniteness.
    # A common normalizer across lags preserves the empirical autocorrelation construction.
    covariances = {}
    for maxlag in plan["lagRadii"]:
        taper = np.maximum(1 - np.abs(lagv)/(maxlag+1), 0)
        covariances[maxlag] = gamma * taper[:, None] * taper[None, :]
    return gamma, covariances, count, valid_count


def check_autocorrelation():
    matrix = np.zeros((3, 3))
    matrix[0, :2] = [2, -3]
    ac = autocorrelation(matrix)
    np.testing.assert_allclose([ac[lag, lag], ac[lag, lag+1], ac[lag, lag-1]], [13, -6, -6],
                               rtol=0, atol=1e-12)


def held_metrics(frame, gamma, covariances):
    h, w = frame["sci"].shape
    outer = cfg["annulus"][1]
    pool = {r: [] for r in radii}
    for y in range(margin+tile_size//2, h-margin, tile_size):
        if y//stripe % 2 != 1:
            continue
        if (y-outer)//stripe != (y+outer)//stripe:
            raise ValueError("Held aperture crosses a stripe")
        for x in range(margin+tile_size//2, w-margin, tile_size):
            point = (x, y)
            measured = aperture(frame, point)
            if measured is None:
                continue
            d2, image, weight, ring, med, spread = pixels(frame, point)
            if np.any(np.abs(image[d2 <= max(radii)**2]-med) > s["plan"]["blankMaxCorePixelMad"]*spread):
                continue
            ring &= np.abs(image - med) <= 4*spread
            for r, (flux, official) in measured.items():
                core = d2 <= r*r
                coefficients = np.zeros_like(image)
                coefficients[core] = 1 / np.sqrt(weight[core])
                coefficients[ring] = -core.sum() / ring.sum() / np.sqrt(weight[ring])
                ac = autocorrelation(coefficients)
                np.testing.assert_allclose(ac[lag, lag], official, rtol=1e-12, atol=0)
                variances = [official, official * gamma[lag, lag]]
                variances.extend(float(np.sum(ac * c)) for c in covariances.values())
                if min(variances) <= 0 or not np.isfinite(variances).all():
                    raise ValueError("Invalid propagated variance")
                pool[r].append(np.r_[flux / np.sqrt(variances), np.sqrt(np.array(variances)/official)])
    result = {}
    keys = ["diagonalOfficial", "diagonalEmpirical"] + [f"covarianceLag{n}" for n in covariances]
    for r, values in pool.items():
        if len(values) < plan["minimumHeld"]:
            raise ValueError("Insufficient independent held apertures")
        values = np.asarray(values)
        details = {}
        for i, key in enumerate(keys):
            z = values[:, i]
            dispersion = scale(z)
            details[key] = {"dispersion": dispersion, "withinOneSigma": float(np.mean(np.abs(z) <= 1)),
                            "medianSigmaOverOfficial": float(np.median(values[:, i+len(keys)])),
                            "withinTolerance": abs(dispersion-1) <= plan["tolerance"]}
        result[r] = {"count": len(values), "models": details}
    return result


check_autocorrelation()
rows = {}
for visit, record in sorted(s["sources"].items()):
    frame, _ = load(visit, record, s["maps"][visit])
    gamma, variants, n, pixels_used = fit_kernel(frame)
    marginal = float(gamma[lag, lag])
    rows[visit] = {
        "trainTiles": n, "trainPixels": pixels_used,
        "marginalVarianceRelativeToOfficial": marginal,
        "adjacentXCorrelation": float(gamma[lag, lag+1] / marginal),
        "adjacentYCorrelation": float(gamma[lag+1, lag] / marginal),
        "kernels": {str(k): v[lag-k:lag+k+1, lag-k:lag+k+1].tolist() for k, v in variants.items()},
        "held": held_metrics(frame, gamma, variants),
    }
print(json.dumps({"schema": plan["schema"], "protocolSha256": sha256(plan_bytes).hexdigest(),
                  "exactSyntheticControls": True, "visits": rows,
                  "nativeStarted": False, "scientificClosure": False},
                 indent=2, sort_keys=True, allow_nan=False))
