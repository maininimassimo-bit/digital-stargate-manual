from hashlib import sha256
import json
from pathlib import Path
import sys


HERE = Path(__file__).parent
BANDS = ("g", "r")
METRICS = (*BANDS, "pairedColor")


def checked(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return value


def library(path, source, place=None):
    context = {"__file__": str(place or path), "__name__": "pinned_dependency"}
    exec(compile(source, str(path), "exec"), context)
    return context


def catalogue_engine(plan):
    source = HERE.parent / "BKL046-DECam-DES-indipendente-v454/verifica.py"
    script = checked(source, plan["p454Code"]).decode()
    substitutions = {
        'm.coadd_object_id, x.distance': 'm.quick_object_id AS coadd_object_id, x.distance',
        'm.extended_class_coadd AS class': 'CASE WHEN m.extended_class_g IN (0,1) AND m.extended_class_r IN (0,1) THEN 0 ELSE 9 END AS class',
        'des_dr2.x1p5__main__gaia_dr3__gaia_source x JOIN des_dr2.main m':
            'delve_dr2.x1p5__objects__gaia_dr3__gaia_source x JOIN delve_dr2.objects m',
        'ON x.id1=m.coadd_object_id': 'ON x.id1=m.quick_object_id',
        'ORDER BY x.id2, m.coadd_object_id': 'ORDER BY x.id2, m.quick_object_id',
    }
    for old, new in substitutions.items():
        assert script.count(old) == 1
        script = script.replace(old, new)
    return library(source, script, HERE / "verifica.py")


def main(mode, output):
    raw = (HERE / "protocollo.json").read_bytes()
    plan = json.loads(raw)
    base = HERE.parent
    p452 = base / "BKL046-DECam-NGC2207-stesso-sistema-v452"
    runner = p452 / "verifica.py"
    compare = library(runner, checked(runner, plan["p452Code"]))
    recipe = json.loads(checked(p452 / "protocollo.json", plan["p452Plan"]))
    samples, spectra = compare["references"](recipe)
    pooled = samples.pop("pooled")
    assert set(pooled) == set(spectra) and len(pooled) == 303
    engine = catalogue_engine(plan)
    refs_delv = {}
    acquisition = {}
    for ccd, group in samples.items():
        directory = HERE / ccd
        if mode == "capture":
            directory.mkdir()
        engine["HERE"] = directory
        matched, receipt = engine["catalog"](dict(plan, nExpected=len(group)), group, mode)
        assert not refs_delv.keys() & matched.keys()
        refs_delv.update(matched)
        acquisition[ccd] = dict(receipt, qualified=len(matched))
    p448 = base / "BKL046-DECam-NGC2207-calibrata-v448/verifica.py"
    script = checked(p448, recipe["v448Code"]).decode()
    prefix, _, _ = script.partition("    programmes = sorted(")
    assert prefix != script
    loader = library(p448, prefix+"    return observed, cohorts, offsets, zero\n")
    observations, cohorts, historical, _ = loader["run"](None)
    p442 = base / "BKL046-DECam-NGC2207-FITS-v442/riscontro.json"
    archived = json.loads(checked(p442, plan["p442Result"]))
    nights = sorted(day for day in archived["nights"] if day > plan["releaseBefore"])
    assert len(nights) == 3 and set(nights) <= observations.keys()
    variants = [key for key in next(iter(spectra.values())) if key.startswith("DR4-figure")]
    cases = {}
    totals = {}
    for variant in variants:
        refs = compare["matched"](samples, spectra, variant, "reference")
        cases[variant] = {}
        for day in nights:
            values = compare["residuals"](observations[day], cohorts, refs)
            cases[variant][day] = {}
            for ccd, group in values.items():
                hold = {sid: magnitudes for sid, magnitudes in group.items() if sid in refs_delv}
                if len(hold) < plan["cuts"]["minStarsPerCcd"]:
                    continue
                target = {sid: {"DELVE": refs_delv[sid]} for sid in hold}
                shift = compare["offsets"](values, refs, ccd, "transported")
                methods = {"raw": {}, "historicalG": {"g": historical[day][ccd]},
                           "transportedG": {"g": shift["g"]}, "transportedBoth": shift}
                cases[variant][day][ccd] = {method: compare["rms"](hold, target, "DELVE", offset)
                                            for method, offset in methods.items()}
        flat = [row for visit in cases[variant].values() for row in visit.values()]
        totals[variant] = {"evaluated": len(flat)}
        for baseline in ("raw", "historicalG"):
            totals[variant][baseline] = {
                "allThreeImproved": sum(all(cell["transportedBoth"][b] < cell[baseline][b] for b in METRICS)
                                        for cell in flat),
                "improvedByMetric": {band: sum(cell["transportedBoth"][band] < cell[baseline][band]
                                               for cell in flat) for band in METRICS}}
    engine["write_json"](Path(output), {"schema": "BKL046_NGC2207_DELVE_REFERENCE_RESULT_V1",
                  "protocolSha256": sha256(raw).hexdigest(), "field": "NGC2207",
                  "matched": len(refs_delv), "nights": nights, "countsByCCD": acquisition,
                  "summary": totals, "cases": cases, "scoringUsesObservationalMagnitudes": True,
                  "independentExposureDates": True, "sharedTelescope": True,
                  "potentialCalibrationOverlapWithPS1": True, "scientificClosures": 0, "nativeStarted": False})


if __name__ == "__main__":
    main(*sys.argv[1:])

