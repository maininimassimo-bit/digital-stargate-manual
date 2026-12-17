import ast
from hashlib import sha256
from io import BytesIO
import json
from math import sqrt
from pathlib import Path
from statistics import mean, median
import sys
import xml.etree.ElementTree as ET


HERE = Path(__file__).parent
PLAN = "7c3997f1fcfa3accb7c596cc8987d148878c421c9d6c830f6e65229b90b09c0f"
BANDS = ("g", "r")
SUMMARY_BANDS = ("g", "r", "pairedColor")


def checked(path, expected):
    value = Path(path).read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"Pin differs: {Path(path).name}")
    return value


def loaded(path, pin):
    return json.loads(checked(path, pin))


def library(path, pin, virtual=None):
    ns = {"__file__": str(virtual or path), "__name__": "pinned_dependency"}
    exec(compile(checked(path, pin), str(path), "exec"), ns)
    return ns


def sky_curves(base, old, synth_plan, settings, xp, runner):
    tree = ast.parse(checked(old, synth_plan["v393Code"]))
    function, = (node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "sky_response")
    scope = {"consume": checked, "ET": ET, "BytesIO": BytesIO, "np": xp["np"], "ns": xp,
             "helpers": runner, "parse_single_table": xp["parse_single_table"]}
    def verify(condition, reason):
        if not condition:
            raise ValueError(reason)
    scope["verify"] = verify
    exec(compile(ast.Module(body=[function], type_ignores=[]), str(old), "exec"), scope)
    paths = {"g": base / "BKL046-DECam-SkyMapper-bande-v340/skymapper-g.vot",
             "r": old.parent / "skymapper-r.vot"}
    return {band: scope["sky_response"](path, settings["skyMapper"+band.upper()], band)
            for band, path in paths.items()}


def decompose(sky, made, decam):
    samples = {}
    for sid, row in sky.items():
        sm = made[sid]["legacySkyMapper"]["ab"]
        dm = made[sid][decam]["ab"]
        terms = {"total": {band: dm[band]-row[band] for band in BANDS},
                 "syntheticPassband": {band: dm[band]-sm[band] for band in BANDS},
                 "sameSystemResidual": {band: sm[band]-row[band] for band in BANDS}}
        for term in terms.values():
            term["pairedColor"] = term["g"]-term["r"]
        for band in SUMMARY_BANDS:
            assert abs(terms["total"][band]-terms["syntheticPassband"][band]
                       -terms["sameSystemResidual"][band]) < 1e-12
        samples[sid] = terms
    fields = {}
    for term in ("total", "syntheticPassband", "sameSystemResidual"):
        fields[term] = {}
        for band in SUMMARY_BANDS:
            values = [sample[term][band] for sample in samples.values()]
            fields[term][band] = {"mean": mean(values), "median": median(values),
                                  "rms": sqrt(mean(value**2 for value in values))}
    return fields


def run(destination):
    base = HERE.parent
    plan = loaded(HERE / "protocollo.json", PLAN)
    previous = base / "BKL046-DECam-NGC2207-XP-v449"
    telescope = loaded(previous / "riscontro.json", plan["v449Result"])
    previous_plan = loaded(previous / "protocollo.json", plan["v449Plan"])
    acquire = library(previous / "verifica.py", plan["v449Code"])
    assert acquire["PLAN"] == plan["v449Plan"]
    calibrated = base / "BKL046-DECam-NGC2207-calibrata-v448"
    calib_plan = loaded(calibrated / "protocollo.json", previous_plan["v448Plan"])
    photometry = base / "BKL046-DECam-NGC2207-fotometria-v443"
    assert calib_plan["v443Result"] == plan["v443Result"]
    photo_report = loaded(photometry / "riscontro.json", plan["v443Result"])
    photo_plan = loaded(photometry / "protocollo.json", calib_plan["v443Plan"])
    p438 = loaded(base / "BKL046-DECam-NGC7793-SkyMapper-v438/protocollo.json", photo_plan["v438Plan"])
    phot = library(base / "BKL046-DECam-NGC1365-SkyMapper-v405/verifica.py",
                   p438["catalogueAndWcs"], photometry / "verifica.py")
    spectra = base / "BKL046-DECam-XP-controllo-v436"
    recipe = loaded(spectra / "protocollo.json", previous_plan["v436Plan"])
    synth = library(spectra / "verifica.py", previous_plan["v436Code"])
    baseline = base / "BKL046-DECam-XP-g-r-v327"
    inputs = loaded(baseline / "protocollo.json", recipe["v327PlanSha256"])
    xp = library(baseline / "confronta.py", recipe["v327CodeSha256"])
    runner = library(base / "BKL046-GaiaXP-ACS-covarianza-standard-v1/verifica.py", inputs["runner"])
    ids_by_ccd = next(iter(photo_report["commonStarMeasurements"].values()))
    ids = set().union(*(row.keys() for row in ids_by_ccd.values()))
    spectra_rows, receipt = acquire["spectral_rows"]("replay", ids, previous_plan, synth, xp["parse_single_table"])
    assert receipt == telescope["catalogueReceiptSha256"]
    weights = xp["response"](inputs, runner)
    legacy = base / "BKL046-DECam-SkyMapper-XP-color-v393"
    settings = loaded(legacy / "protocollo.json", plan["v393Plan"])
    assert settings["v327Code"] == recipe["v327CodeSha256"] and settings["v327Plan"] == recipe["v327PlanSha256"]
    weights["legacySkyMapper"] = sky_curves(base, legacy / "verifica.py", plan, settings, xp, runner)
    solution, made, rejected, received = synth["synthetic"](plan, inputs, xp, ids, weights, runner, spectra_rows)
    assert len(made) == telescope["qualified"] == 303 and received == telescope["received"]
    assert rejected == telescope["rejected"] and solution == telescope["modelSolutionId"]
    sky = {}
    for ccd, names in ids_by_ccd.items():
        records = photo_report["catalogue"][ccd]
        checked(photometry / f"{ccd}.adql", records["querySha256"])
        checked(photometry / f"{ccd}.vot", records["replySha256"])
        _, available = phot["catalogue"](ccd, *records["box"], False)
        sky[ccd] = {row["id"]: {band: row[band] for band in BANDS}
                    for row in available if row["id"] in names and row["id"] in made}
        assert len(sky[ccd]) == telescope["spectralCoverageByCcd"][ccd]
    pooled = {sid: value for group in sky.values() for sid, value in group.items()}
    assert pooled.keys() == made.keys()
    samples = {**sky, "pooled": pooled}
    result = {model: {key: decompose(group, made, model) for key, group in samples.items()}
              for model in ("reference", "instrumentOnly")}
    synth["report"](Path(destination), {"schema": "BKL046_DECAM_NGC2207_CATALOGUE_DECOMPOSITION_RESULT_V1",
                    "protocolSha256": PLAN, "stars": len(pooled), "spectralCoverageByCcd": telescope["spectralCoverageByCcd"],
                    "result": result, "legacySkyMapperPassbands": True, "fitMade": False,
                    "absoluteCalibrationQualified": False, "nativeStarted": False, "scientificClosures": 0})


if __name__ == "__main__":
    run(sys.argv[1])

