from hashlib import sha256
import json
from pathlib import Path
import sys

protocol, reference, packages = map(Path, sys.argv[1:4])
sys.path.insert(0, str(packages))
import numpy as np

raw = protocol.read_bytes()
pin = "147f7c1d2c7c2e15d6c32293165dc52b59f4dc46272aca582957b1a339c947cf"
if sha256(raw).hexdigest() != pin:
    raise ValueError("Frozen experiment protocol changed")
p = json.loads(raw)
if sha256(reference.read_bytes()).hexdigest() != p["referenceSha256"]:
    raise ValueError("Reference protocol changed")

n = p["gridSide"]
y, x = np.indices((n, n), dtype=float) - n // 2
pos = np.stack((x, y), axis=-1)
r2 = x * x + y * y
ap = r2 <= p["apertureRadius"] ** 2
r0, r1 = p["annulusRadii"]
ring = (r2 >= r0 ** 2) & (r2 <= r1 ** 2)
design = np.concatenate((np.ones((n, n, 1)), pos), axis=-1)
target = design[ap].sum(axis=0)
limit = p["diagnosticBiasLimitElectrons"]
amp = p["hiddenBackgroundPeakElectrons"]

# C2 perturbation supported strictly inside the inner annulus radius.
hidden = amp * np.maximum(1 - r2 / r0 ** 2, 0) ** 3
assert np.array_equal(hidden[ring], np.zeros(ring.sum()))
integrated = float(hidden[ap].sum())
sky0 = float(ap.sum() * p["centerBackgroundElectrons"])
flux0 = p["totalApertureCountsElectrons"] - sky0
flux1 = flux0 - integrated
assert flux1 > 0 and integrated > 2 * limit

results = {}
for geometry in p["geometries"]:
    mask = {"full": ring, "half": ring & (x < 0)}[geometry]
    matrix = design[mask]
    if np.linalg.matrix_rank(matrix) != 3:
        raise ValueError("Sky geometry cannot reproduce an affine background")
    weights = target @ np.linalg.pinv(matrix)
    np.testing.assert_allclose(weights @ matrix, target, atol=1e-10, rtol=0)
    # Taylor remainder at the aperture center: |R(z)| <= H * ||z||^2 / 2.
    remainder_factor = 0.5 * (r2[ap].sum() + abs(weights) @ r2[mask])
    # Exact worst case within the smaller class of constant Hessians.
    q_ap, q_sky = pos[ap], pos[mask]
    quadratic_form = q_ap.T @ q_ap - (q_sky.T * weights) @ q_sky
    eigenvalues, vectors = np.linalg.eigh(quadratic_form)
    worst_hessian = (vectors * np.sign(eigenvalues)) @ vectors.T
    exact_factor = 0.5 * abs(eigenvalues).sum()
    adversarial_sky = 0.5 * np.einsum("ni,ij,nj->n", q_sky, worst_hessian, q_sky)
    adversarial_ap = 0.5 * np.einsum("ni,ij,nj->n", q_ap, worst_hessian, q_ap)
    np.testing.assert_allclose(adversarial_ap.sum() - weights @ adversarial_sky,
                               exact_factor, atol=1e-9, rtol=0)
    results[geometry] = dict(
        skyPixels=int(mask.sum()), sumAbsWeights=float(abs(weights).sum()),
        negativeWeights=int((weights < -1e-12).sum()),
        generalTaylorFactor=float(remainder_factor),
        constantHessianWorstFactor=float(exact_factor),
        sufficientHessianLimit=float(limit / remainder_factor),
        maximumSafeHessianInQuadraticClass=float(limit / exact_factor),
    )

print(json.dumps(dict(
    schema="BKL046_APERTURE_BACKGROUND_IDENTIFIABILITY_RESULT_V1",
    protocolSha256=pin, numpyVersion=np.__version__, aperturePixels=int(ap.sum()),
    indistinguishableMeans=dict(
        annexPixelsExactlyEqual=True,
        sameIntegratedApertureCounts=p["totalApertureCountsElectrons"],
        sourceFluxA=flux0, sourceFluxB=flux1,
        minimumWorstCaseAbsoluteError=integrated / 2,
        smoothPerturbationHessianNormBound=6 * amp / r0 ** 2,
    ),
    geometries=results, observedFrames=0, nativeExecutions=0, scientificClosures=0,
), indent=2, allow_nan=False))