"""Use observed ZTF cell levels and DQ support to separate two injected response templates."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

DESIGN = "4ed8b8d81306b071e700f0930575e7e0de1830f3b28c3963a3c4a3817c5a2994"


def checked(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Exact input differs: {path.name}")
    return raw


def cell_data(science, dq, protocol, np):
    if science.shape != dq.shape or science.ndim != 2:
        raise ValueError("DQ geometry differs")
    size, minimum = protocol["cellPx"], protocol["minDqZeroFiniteFraction"]
    height, width = science.shape
    levels, basis, groups = [], [], []
    mode = protocol["spatialTemplate"]
    angle = np.deg2rad(mode["angleDeg"])
    sectors = protocol["sectorsPerAxis"]
    for row in range(0, height - size + 1, size):
        for col in range(0, width - size + 1, size):
            image = science[row:row+size, col:col+size]
            valid = np.isfinite(image) & (dq[row:row+size, col:col+size] == 0)
            if np.count_nonzero(valid) < minimum * size**2:
                continue
            levels.append(np.median(image[valid]))
            x, y = col + (size - 1)/2, row + (size - 1)/2
            phase = np.deg2rad(mode["phaseDeg"]) + 2*np.pi*(x*np.cos(angle)+y*np.sin(angle))/mode["periodPx"]
            basis.append(np.sin(phase))
            groups.append((int(y)*sectors//height)*sectors+int(x)*sectors//width)
    normalizer = np.median(levels)
    if not np.isfinite(normalizer) or normalizer <= 0 or len(set(groups)) != sectors**2:
        raise ValueError("Invalid sky normalization or spatial support")
    return np.asarray(basis), np.asarray(levels)/normalizer, np.asarray(groups), float(normalizer)


def designs(phi, local_levels, doses, np):
    additive = np.tile(phi, len(doses))
    gain = np.concatenate([phi*local_levels*dose for dose in doses])
    return np.column_stack((additive, gain))


def relative_orthogonal_gain(matrix, np):
    a, g = matrix.T
    projection = g - a * (np.dot(a, g) / np.dot(a, a))
    return float(np.linalg.norm(projection) / np.linalg.norm(g))


def rms(samples, np):
    return np.sqrt(np.mean(np.square(samples), axis=0))


def scenario(matrix, blocks, protocol, rng, np):
    repeats = protocol["repeats"]
    noise = rng.normal(0, protocol["cellDeltaNoiseSigmaDn"], (len(matrix), repeats))
    values = {}
    condition = []
    fractions = []
    for block in np.unique(blocks):
        validation = blocks == block
        training = ~validation
        if not validation.any() or np.linalg.matrix_rank(matrix[training]) != 2:
            raise ValueError("Unsupported design in observed field")
        condition.append(float(np.linalg.cond(matrix[training])))
        fractions.append(relative_orthogonal_gain(matrix[training], np))
    for label, beta in protocol["truths"].items():
        beta = np.asarray(beta)
        truth = matrix @ beta
        observations = truth[:, None] + noise
        prediction = np.empty_like(observations)
        beta_errors = []
        for block in np.unique(blocks):
            validation = blocks == block
            training = ~validation
            estimated = np.linalg.lstsq(matrix[training], observations[training], rcond=None)[0]
            beta_errors.append(rms(estimated.T-beta, np))
            prediction[validation] = matrix[validation] @ estimated
        errors = rms((prediction - truth[:, None]).T, np)
        values[label] = dict(heldOutErrorMedianDn=float(np.median(errors)),
                             heldOutErrorP90Dn=float(np.percentile(errors, 90)),
                             medianCoefficientRmseDn=np.median(beta_errors, axis=0).tolist())
    return dict(trainingConditionMinMedianMax=np.percentile(condition, [0,50,100]).tolist(),
                trainingGainOrthogonalFractionMinMedianMax=np.percentile(fractions, [0,50,100]).tolist(),
                cases=values)


def self_test(np):
    phi = np.array([-.7, .4, .9, -.2])
    flat = np.ones(4)
    one = designs(phi, flat, [1], np)
    assert np.linalg.matrix_rank(one) == 1
    varied = designs(phi, flat, [.95, 1.05], np)
    assert np.linalg.matrix_rank(varied) == 2
    assert np.isclose(relative_orthogonal_gain(varied, np), .05/np.sqrt(1+.05**2))
    beta = np.array([16., -10.])
    np.testing.assert_allclose(np.linalg.lstsq(varied, varied@beta, rcond=None)[0], beta, rtol=0, atol=1e-10)


def main(store, runtime, protocol_path, output):
    sys.path.insert(0, str(runtime))
    import astropy
    from astropy.io import fits
    import numpy as np
    if (np.__version__, astropy.__version__) != ("2.3.5", "7.2.0"):
        raise ValueError("Unexpected scientific runtime")
    protocol = json.loads(protocol_path.read_bytes())
    design = json.loads(checked(store/"BKL046-MARS-ZTF-soggetto-scientifico-20261204/soggetto.json", DESIGN))
    members = {Path(item["path"]).name: item for item in design["ztfFrames"]}
    self_test(np)
    report = {}
    for field in protocol["fields"]:
        arrays = {}
        for role, suffix in (("science","sci"), ("dq","dq")):
            item = members[f"{field}-{suffix}.fits"]
            arrays[role] = fits.getdata(BytesIO(checked(store/item["path"], item["sha256"])), memmap=False)
        phi, local_levels, blocks, sky = cell_data(arrays["science"], arrays["dq"], protocol, np)
        runs = []
        for doses in protocol["illuminationScenarios"]:
            matrix = designs(phi, local_levels, doses, np)
            result = scenario(matrix, np.tile(blocks, len(doses)), protocol,
                              np.random.default_rng(protocol["seed"]), np)
            runs.append(dict(doses=doses, **result))
        report[field] = dict(eligibleCells=len(phi), medianSkyDn=sky, blocks=len(set(blocks)),
                             relativeCellMedianP05P50P95=np.percentile(local_levels, [5,50,95]).tolist(),
                             scenarios=runs)
    result = dict(schema="BKL046_ZTF_ADDITIVE_GAIN_REAL_DQ_DESIGN_FIXTURE_V1",
                  protocolSha256=sha256(protocol_path.read_bytes()).hexdigest(), designSha256=DESIGN,
                  observedCellsAndDq=True, injectedPairedDeltaAndNoise=True, nativeExecutions=0,
                  scientificClosures=0, fields=report)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(result, writer, sort_keys=True, indent=2, allow_nan=False)
        writer.write("\n")


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
