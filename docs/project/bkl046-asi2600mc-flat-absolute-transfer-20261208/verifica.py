"""Measure absolute calibrated flat noise from held whole exposure pairs."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

PLAN_SHA = "33f5a4674f14af3e801823ca0ad0a3b752d918449bc9558e9e147a986e8b971d"


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"SOURCE_PIN: {path.name}")
    return raw


def main(runtime, archives, calibration, output):
    root = Path(__file__).parent
    plan = json.loads(checked(root / "protocollo.json", PLAN_SHA).decode("utf-8-sig"))
    baseline = root.parent / "BKL046-ASI2600MC-Rumore-Coppie-Escluse-20261207"
    source = checked(baseline / "verifica.py", plan["historicalDriverSha256"]).decode()
    saved = checked(baseline / "tutti-gli-esiti.json.gz", plan["historicalDetailsSha256"])

    series = 'SERIES = {"dark":("Darks_180s.zip","Dark",180), "shortDark":("Offsets_3s.zip","Bias",3)}'
    sample = '                    empirical=np.var(sums,axis=1,ddof=1)'
    if source.count(series) != 1 or source.count(sample) != 1:
        raise ValueError("BASELINE_INTERFACE")
    source = source.replace(series, series[:-1] + ', "flat":("Flats_3s.zip","Flat",3)}')
    source = source.replace(sample, sample +
                            '\n                    remember(group,tile,band,phase,scalar,sums,empirical,full_factor,diag_factor)')
    samples = {}

    def remember(group, tile, band, phase, scalar, sums, empirical, shared, diagonal):
        key = (group, tile, band, phase)
        assert key not in samples and len(scalar) == len(sums) == len(empirical) == plan["flatTrials"]
        samples[key] = (scalar, sums, empirical, shared, diagonal)

    with TemporaryDirectory(prefix="ASI2600-flat-proof-") as directory:
        replay = Path(directory) / "baseline"
        scope = {"__name__": "flat_replay", "remember": remember}
        exec(compile(source, str(baseline / "verifica.py"), "exec"), scope)
        scope["main"](runtime, archives, calibration, baseline / "protocollo.json", replay)
        replayed = json.loads(gzip.decompress((replay / "tutti-gli-esiti.json.gz").read_bytes()))
    dark_cases = [row for row in replayed if row["series"] in ("dark", "shortDark")]
    if dark_cases != json.loads(gzip.decompress(saved)):
        raise ValueError("HISTORICAL_DARK_CASES_CHANGED")

    import numpy as np
    detailed = []
    for (group, tile, band, phase), (scalars, sums, empirical, shared, diagonal) in samples.items():
        if group != "flat":
            continue
        dscalars, _, dempirical, dshared, ddiagonal = samples["shortDark", tile, band, phase]
        assert shared == dshared and diagonal == ddiagonal
        for index, held in enumerate(sums):
            mask = np.arange(len(sums)) != index
            train = {
                "sameFlat": (scalars[mask], empirical[mask]),
                "matchedDark": (dscalars, dempirical),
            }
            predictions = {}
            for key, (scale, measured) in train.items():
                models = dict(diagonal=float(scale.mean() * diagonal), sharedWeights=float(scale.mean() * shared),
                              empiricalOtherPairs=float(measured.mean()))
                predictions[key] = {}
                for model, variance in models.items():
                    assert variance > 0 and empirical[index] > 0
                    predictions[key][model] = dict(varianceRatio=float(variance / empirical[index]),
                        exceedances=int(np.sum(np.abs(held / np.sqrt(variance)) > 1.959963984540054)))
            detailed.append(dict(tile=tile, band=band, phase=phase, pair=index, samples=len(held), results=predictions))

    assert len(dark_cases) == 2520 and len(detailed) == 1260
    summary = {}
    for phase in range(5):
        relevant = [row for row in detailed if row["phase"] == phase]
        groups = {}
        for group in plan["trainingGroups"]:
            models = {}
            for model in plan["models"]:
                pair_rates = []
                flat = [row["results"][group][model] for row in relevant]
                for pair in range(plan["flatTrials"]):
                    held_rows = [row for row in relevant if row["pair"] == pair]
                    pair_rates.append(sum(row["results"][group][model]["exceedances"] for row in held_rows)
                                      / sum(row["samples"] for row in held_rows))
                ratios = np.array([row["varianceRatio"] for row in flat])
                models[model] = dict(medianVarianceRatio=float(np.median(ratios)),
                                     medianAbsoluteVarianceError=float(np.median(abs(ratios - 1))),
                                     p95AbsoluteVarianceError=float(np.percentile(abs(ratios - 1), 95)),
                                     exceedanceFraction=sum(row["exceedances"] for row in flat) /
                                                        sum(row["samples"] for row in relevant),
                                     wholePairFractions=pair_rates)
            groups[group] = models
        summary[str(phase)] = groups
    output.mkdir()
    details = gzip.compress(scope["encode"](detailed), compresslevel=9, mtime=0)
    with (output / "tutti-gli-esiti.json.gz").open("xb") as file:
        file.write(details)
    report = dict(schema="BKL046_ASI2600MC_FLAT_ABSOLUTE_TRANSFER_V1", planSha256=PLAN_SHA,
                  historicalDarkCasesReplayedExactly=len(dark_cases), detailedArchiveSha256=sha256(details).hexdigest(),
                  flatCases=len(detailed), wholePairs=plan["flatTrials"], lightLevels=1, summary=summary,
                  photonTransferGainQualified=False, doseLinearityQualified=False,
                  scientificClosures=0, nativeExecutions=0)
    with (output / "riscontro.json").open("xb") as file:
        file.write(scope["encode"](report))


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))