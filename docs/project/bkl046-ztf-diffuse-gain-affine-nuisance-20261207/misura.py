"""Test scale-dependent separation of sky and gain after per-night nuisance projection."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import warnings

PERIODS = (128, 512, 2048, 8192)
ANGLES = (0, 45, 90)
PINS = {
    "engine": "a0c7ed075d04470b780516b499b29dda6142bba0f6321df5839ec780ea83b5b7",
    "protocol": "f224200a455d0de2b4dfec61ba57b68bdc86208f5d1d23a65ef8f7ddb60c034d",
    "baseline": "b21a967e9726f2fe98df80ffcb3265d819a18f2151ce55650539c9bbcb6a369a",
}

def read(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"{path.name}: pin differs")
    return data

source, previous, runtime, output = map(Path, sys.argv[1:])
sys.path.insert(0, str(runtime))
import numpy as np
import astropy
from astropy.io import fits
from astropy.wcs import FITSFixedWarning, WCS

if (np.__version__, astropy.__version__) != ("2.3.5", "7.2.0"):
    raise ValueError("Unexpected scientific runtime")
warnings.filterwarnings("ignore", category=FITSFixedWarning)

engine = previous / "misura.py"
code = read(engine, PINS["engine"]).decode("utf-8-sig")
protocol = json.loads(read(previous / "protocollo.json", PINS["protocol"]))
baseline = json.loads(read(previous / "riscontro.json", PINS["baseline"]))
helpers = {}
exec(compile(code[:code.index("def main(")], str(engine), "exec"), helpers)
patch = code[code.index("def measure_field("):code.index("    scale = ")]
patch += "    return xx[common], yy[common], response, counts\n"
exec(compile(patch, str(engine), "exec"), helpers)
acquisition = json.loads(helpers["checked"](source / "acquisizione-v3.json", helpers["ACQUISITION"]))

def scaled_position(axis):
    return (axis - axis.mean()) / np.ptp(axis)

def project(blocks, basis):
    if basis is None:
        return blocks
    q, _ = np.linalg.qr(basis, mode="reduced")
    return blocks - q @ (q.T @ blocks)

def characterize(blocks, basis):
    projected = project(blocks, basis)
    raw, cleaned = (matrix.reshape(-1, 4) for matrix in (blocks, projected))
    _, sigmas, rotation = np.linalg.svd(cleaned, full_matrices=False)
    threshold = np.finfo(float).eps * max(cleaned.shape) * np.linalg.norm(raw, 2)
    rank = int(np.count_nonzero(sigmas > threshold))
    summary = {"rank": rank, "singularRatio": float(sigmas[-1]/sigmas[0]),
               "minimumSingularValueRelativeToUnprojectedMaximum": float(sigmas[-1]/np.linalg.norm(raw, 2)),
               "additiveNormRetained": float(np.linalg.norm(cleaned[:, :2])/np.linalg.norm(raw[:, :2])),
               "gainNormRetained": float(np.linalg.norm(cleaned[:, 2:])/np.linalg.norm(raw[:, 2:]))}
    if rank == 4:
        variance = (rotation.T/sigmas**2) @ rotation
        summary["maxGainCoefficientSigmaForUnitCellNoise"] = float(np.sqrt(np.linalg.eigvalsh(variance[2:, 2:])[-1]))
    return summary

def family(phi, levels):
    repeated = np.broadcast_to(phi, (len(levels), *phi.shape))
    return np.concatenate([repeated, repeated * levels[..., None]], axis=-1)

def analyze(field, visits):
    x, y, levels, counts = helpers["measure_field"](visits, protocol, np)
    prior = baseline["fields"][field]
    if len(x) != prior["commonCells"] or counts != prior["validByNight"]:
        raise ValueError("Common DQ support differs")
    phi = np.sin(np.deg2rad(15) + 2*np.pi*(x+y)/(512*np.sqrt(2)))
    benchmark = helpers["metrics"](np.tile(phi, 4), (levels*phi).ravel(), np)
    np.testing.assert_allclose(benchmark["condition"], prior["designs"]["observedLevels"]["condition"], rtol=1e-12)
    constant = np.ones((len(x), 1))
    affine = np.column_stack((constant, scaled_position(x), scaled_position(y)))
    if np.linalg.matrix_rank(affine) != 3:
        raise ValueError("Affine nuisance design is not full rank")
    known = np.broadcast_to(np.array([.95, 1.05, .95, 1.05])[:, None], levels.shape)
    repeated = np.broadcast_to(np.median(levels, axis=0), levels.shape)
    observed = {}
    for period in PERIODS:
        for angle in ANGLES:
            theta = np.deg2rad(angle)
            phase = 2*np.pi*(x*np.cos(theta)+y*np.sin(theta))/period
            spatial = np.column_stack((np.sin(phase), np.cos(phase)))
            variants = {name: family(spatial, per_cell) for name, per_cell in (
                ("repeatedCellMedian", repeated), ("observedLevels", levels), ("knownFivePercentControl", known)
            )}
            same = characterize(family(spatial, np.ones_like(levels)), affine)
            # On the 64 px lattice the axis-aligned 128 px second quadrature aliases.
            spatial_rank = 1 if period == 128 and angle in (0, 90) else 2
            if (same["rank"] != spatial_rank or
                    characterize(variants["knownFivePercentControl"], affine)["rank"] != 2 * spatial_rank):
                raise ValueError(f"Known-rank controls failed: {field} {period}/{angle}")
            row = {key: {mode: characterize(matrix, model) for mode, model in
                         (("noNuisance", None), ("nightConstant", constant), ("nightAffine", affine))}
                   for key, matrix in variants.items()}
            row["observedNightOmissionsWithAffine"] = {
                visit[0]: characterize(np.delete(variants["observedLevels"], i, axis=0), affine)
                for i, visit in enumerate(visits)
            }
            observed[f"{period}px/{angle}deg"] = row
    return {"cells": len(x), "benchmarkObservedCondition": benchmark["condition"],
            "rankControlsPassed": True, "grid": observed}

fields = {}
for field in protocol["fields"]:
    roster = {}
    for record in acquisition["inputs"]:
        if record["field"] == field:
            roles = roster.setdefault(record["referenceId"], {})
            if record["role"] in roles:
                raise ValueError("Duplicate observation file")
            roles[record["role"]] = record
    visits = helpers["read_visits"](source, field, roster, fits, WCS, np)
    fields[field] = analyze(field, visits)
receipt = {"schema": "BKL046_ZTF_DIFFUSE_GAIN_NIGHT_NUISANCE_DESIGN_V1",
           "pins": {**PINS, "acquisition": helpers["ACQUISITION"]}, "fields": fields,
           "measuredDetectorGain": False, "independentIlluminationCalibration": False,
           "nativeExecutions": 0, "scientificClosures": 0}
with output.open("x", encoding="utf-8", newline="\n") as writer:
    writer.write(json.dumps(receipt, sort_keys=True, indent=2, allow_nan=False) + "\n")
