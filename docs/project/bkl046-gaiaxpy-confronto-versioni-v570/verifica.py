import argparse
import ast
from hashlib import sha256
from io import BytesIO
import json
from numbers import Number
from pathlib import Path
import sys
from urllib.request import urlopen
from zipfile import ZipFile

parser = argparse.ArgumentParser()
parser.add_argument("--numpy-path", type=Path)
parser.add_argument("--historical-dir", type=Path, required=True)
parser.add_argument("--mode", choices=("capture", "replay"), required=True)
args = parser.parse_args()
if args.numpy_path:
    sys.path.insert(0, str(args.numpy_path.resolve()))
import numpy as np

here = Path(__file__).parent
plan_bytes = (here / "protocollo.json").read_bytes()
plan = json.loads(plan_bytes)
prior = args.historical_dir.resolve()
historic = (prior / "Studio-GaiaXPy-campionamento-contratti-v1.json").read_bytes()
if sha256(historic).hexdigest() != plan["historicalReportSha256"]:
    raise ValueError("Historical witness differs")
expected = json.loads(historic)
tolerance = {"rtol": plan["rtol"], "atol": plan["atol"]}
paths = {name: f"gaiaxpy/spectrum/{name}.py" for name in (
    "sampled_spectrum", "absolute_sampled_spectrum", "calibration_absolute_sampled_spectrum")}


class Bands:
    bp, rp = "bp", "rp"


def method(raw, classname, name, env):
    tree = ast.parse(raw)
    cls, = (node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == classname)
    fn, = (node for node in cls.body if isinstance(node, ast.FunctionDef) and node.name == name)
    fn.decorator_list = []
    code = ast.Module(body=[fn], type_ignores=[])
    exec(compile(ast.fix_missing_locations(code), f"{classname}.{name}", "exec"), env)
    return env[name]


class ArtificialSpectrum:
    def __init__(self, stdev, std_errors, coefficients, correlation):
        self.stdev = stdev
        self.coefficients = np.asarray(coefficients)
        scale = np.diag(np.asarray(std_errors)/stdev)
        self.covariance = scale @ correlation @ scale

    def get_standard_deviation(self):
        return self.stdev

    def get_coefficients(self):
        return self.coefficients

    def get_covariance(self):
        return self.covariance


class ArtificialBasis:
    def __init__(self, values):
        self.values = values

    def get_design_matrix(self):
        return self.values


class Out:
    pass


def compare(source):
    sampled = source["sampled_spectrum"]
    absolute = source["absolute_sampled_spectrum"]
    calibrated = source["calibration_absolute_sampled_spectrum"]
    env = {"np": np, "ndarray": np.ndarray, "nan": np.nan, "Number": Number, "BANDS": Bands}
    flux, error, cov = (method(sampled, "SampledSpectrum", field, env) for field in
                        ("_sample_flux", "_sample_error", "_sample_covariance"))
    merge_output = method(calibrated, "CalibrationAbsoluteSampledSpectrum", "__merge_output", env)
    correlation = np.array([[1., .3], [.3, 1.]])
    design = np.array([[1., 2., .5], [.1, .4, 1.]])
    merge = {"bp": np.array([1., .4, 0.]), "rp": np.array([0., .6, 1.])}
    xp = {"bp": ArtificialSpectrum(1.0600582, [2., 3.], [4., 1.], correlation),
          "rp": ArtificialSpectrum(1.2928017, [1.5, 2.5], [2., 3.], correlation)}
    basis = {key: ArtificialBasis(design) for key in xp}
    conditional = sum(((design.T @ sp.covariance @ design) * sp.stdev**2)
                      * np.outer(merge[band], merge[band]) for band, sp in xp.items())
    out = Out()
    if merge_output.__code__.co_argcount == 4:
        split = {band: {"flux": flux(sp.coefficients, design),
                        "error": error(sp.covariance, design, sp.stdev),
                        "cov": cov(sp.covariance, design)} for band, sp in xp.items()}
        merge_output(out, split, merge, True)
        marginal = out.error**2
        path = "legacy_two_band_merge"
    elif merge_output.__code__.co_argcount == 3:
        class AbsoluteSampledSpectrum:
            apply_truncation = staticmethod(method(absolute, "AbsoluteSampledSpectrum", "apply_truncation", env))
        env["AbsoluteSampledSpectrum"] = AbsoluteSampledSpectrum
        generated = method(absolute, "AbsoluteSampledSpectrum", "generate_spectra", env)
        merge_vars = method(absolute, "AbsoluteSampledSpectrum", "merge_variables", env)
        out._sample_flux, out._sample_error, out._sample_covariance = flux, error, cov
        out.available_bands, out.truncation = list(xp), {}
        out.merge, out.with_correlation = merge, True
        out.merge_variables = lambda split: merge_vars(out, split)
        split = generated(out, xp, basis, True)
        merge_output(out, split, "dr3")
        marginal = out.flux_error**2
        path = "weighted_two_band_generation_and_merge"
    else:
        raise ValueError("Unsupported merge method signature")
    np.testing.assert_allclose(marginal, np.diag(conditional), **tolerance)
    return {
        "path": path, "covariance": out.covariance.tolist(), "errorsSquared": marginal.tolist(),
        "maxAsymmetry": float(np.max(np.abs(out.covariance-out.covariance.T))),
        "maxDiagonalError": float(np.max(np.abs(out.covariance.diagonal()-marginal))),
        "maxConditionalMatrixError": float(np.max(np.abs(out.covariance-conditional))),
        "matchesConditionalCovariance": bool(np.allclose(out.covariance, conditional, **tolerance)),
        "reproducesHistoricalAsymmetry": bool(np.allclose(
            out.covariance, np.asarray(expected["sourceMergeCovariance"]), **tolerance)),
    }


def download(url, maximum):
    with urlopen(url, timeout=30) as reply:
        raw = reply.read(maximum+1)
    if len(raw) > maximum:
        raise ValueError("Download exceeded pinned bound")
    return raw


historical_pins = {
    "sampled_spectrum": "adc8127095ff301bf6ec99f0cb73cfc5968a678632401fbb05a02d54a8f84d59",
    "absolute_sampled_spectrum": "4d009fa97e7ba8d73de8ac51d934ad6a820e958db75f787fee0f352d97b59ce8",
    "calibration_absolute_sampled_spectrum": "3176e717d0fc41f2aad37ae11307234f247ef42a9e65c97f3c5ac88a8393939e",
}
historic_sources = {}
for name in paths:
    item = prior / "upstream" / f"Source-GaiaXPy-{name}-pinned-v1.py"
    data = item.read_bytes()
    if sha256(data).hexdigest() != historical_pins[name]:
        raise ValueError(f"Historical upstream pin differs: {name}")
    historic_sources[name] = data
reports = {
    "historicalCommit": compare(historic_sources),
}
if not reports["historicalCommit"]["reproducesHistoricalAsymmetry"]:
    raise ValueError("Historical synthetic witness differs")
for spec in plan["wheels"]:
    wheel = here / spec["filename"]
    if args.mode == "capture" and not wheel.exists():
        payload = download(spec["url"], spec["size"])
        if sha256(payload).hexdigest() != spec["sha256"]:
            raise ValueError("Wheel acquisition differs")
        with wheel.open("xb") as file:
            file.write(payload)
    payload = wheel.read_bytes()
    if len(payload) != spec["size"] or sha256(payload).hexdigest() != spec["sha256"]:
        raise ValueError("Wheel bytes differ")
    with ZipFile(BytesIO(payload)) as archive:
        source = {name: archive.read(path) for name, path in paths.items()}
    for name, path in paths.items():
        remote_path = here / f'{spec["version"]}-{name}.py'
        if args.mode == "capture":
            base = f'https://raw.githubusercontent.com/gaia-dpci/GaiaXPy/{spec["tagCommit"]}/src/'
            raw = download(base+path, 1000000)
            if raw != source[name]:
                raise ValueError("Wheel source differs from the release commit")
            if not remote_path.exists():
                with remote_path.open("xb") as file:
                    file.write(raw)
        if remote_path.read_bytes() != source[name]:
            raise ValueError("Source readback differs")
    reports[spec["version"]] = compare(source) | {
        "tagCommit": spec["tagCommit"], "wheelMatchesTagForTestedFiles": True,
        "sourceHashes": {k: sha256(v).hexdigest() for k, v in source.items()}}
print(json.dumps({
    "schema": plan["schema"], "protocolSha256": sha256(plan_bytes).hexdigest(),
    "numpyVersion": np.__version__, "reports": reports, "realCatalogueUsed": False,
    "fullPackageEntryPointInvoked": False, "nativeCalls": 0, "scientificClosures": 0,
}, indent=2, sort_keys=True, allow_nan=False))
