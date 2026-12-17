"""Measure guarded annulus transfer on the two frozen 30 Doradus apertures."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

POLICY_SHA256 = "ef44274f257a74a6d60a005117df33b6bdb32b86de1cc4464e530605d2ba235e"


def verified(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"SOURCE_PIN: {path.name}")
    return raw


def main(runtime, scipy, archive, output):
    root = Path(__file__).parent
    policy = json.loads(verified(root / "protocollo.json", POLICY_SHA256).decode("utf-8-sig"))
    baseline = root.parent / "BKL046-30Dor-Nuove-Aperture-Continuo-20261207"
    baseline_report = verified(baseline / "riscontro.json", policy["continuumReportSha256"])
    driver = baseline / "verifica.py"
    source = verified(driver, policy["continuumSourceSha256"]).decode("utf-8-sig")

    sys.path[:0] = [str(runtime), str(scipy)]
    import numpy as np
    outcomes = []

    def capture(radius, x, y, label, tile, xx, yy, maps, aperture, ring):
        dx, dy = xx - x, yy - y
        guard = policy["guardArcsecToQuadrantAxes"]
        guarded = ring & (np.abs(dx) >= guard) & (np.abs(dy) >= guard)
        quadrant = (dx >= 0).astype(int) + 2 * (dy >= 0).astype(int)
        reference, broad = maps["published"], maps["rawR"]
        for fold in range(4):
            training = guarded & (quadrant != fold)
            held = guarded & (quadrant == fold)
            train_count, held_count = int(training.sum()), int(held.sum())
            row = dict(radiusArcsec=radius, scenario=label, tile=tile, heldQuadrant=fold,
                       trainingPoints=train_count, heldPoints=held_count, aperturePoints=int(aperture.sum()))
            if train_count < policy["minimumTrainingPoints"] or held_count < policy["minimumValidationPoints"]:
                outcomes.append(dict(row, status="INSUFFICIENT_SUPPORT"))
                continue
            assert not np.any(training & held) and not np.any(aperture & (training | held))
            center, scale = float(broad[training].mean()), float(broad[training].std())
            if not np.isfinite(scale) or scale <= 0:
                raise ValueError("BROAD_SCALE")
            standardized = (broad - center) / scale
            design = np.column_stack((np.ones(train_count), standardized[training]))
            contrast = lambda image: float(image[aperture].mean() - image[held].mean())
            target = contrast(reference)
            cases = {}
            for name in policy["candidateModels"]:
                fixed = maps[name]
                residual = reference[training] - fixed[training]
                coeff, _, rank, _ = np.linalg.lstsq(design, residual, rcond=None)
                if rank != 2:
                    raise ValueError("RECTIFICATION_DESIGN_RANK")
                corrected = {
                    "fixed": fixed,
                    "offset": fixed + residual.mean(),
                    "offsetAndR": fixed + coeff[0] + coeff[1] * standardized,
                }
                estimates = {}
                for mode, image in corrected.items():
                    value = contrast(image)
                    estimates[mode] = dict(contrastDn=value, apertureErrorDn=value - target,
                                           heldRingRmsDn=float(np.sqrt(np.mean((image[held] - reference[held]) ** 2))),
                                           signAgreement=bool(np.sign(value) == np.sign(target)))
                assert abs(estimates["fixed"]["contrastDn"] - estimates["offset"]["contrastDn"]) < 1e-8
                cases[name] = dict(ringFitRDelta=float(coeff[1] / scale), estimates=estimates)
            outcomes.append(dict(row, status="EVALUATED", publishedContrastDn=target, models=cases))

    needle = '            row[label]["tiles"][tile] = dict(medianRingContrast=med,meanRingContrast=avg,linearTerms=parts)'
    if source.count(needle) != 1:
        raise ValueError("FROZEN_REPLAY_BOUNDARY")
    follow = "\n            capture(radius,x,y,label,tile,xx,yy,maps,a,b)"
    with TemporaryDirectory(prefix="30dor-held-ring-") as directory:
        replay = Path(directory) / "baseline.json"
        previous_argv = sys.argv
        try:
            sys.argv = [str(driver), str(runtime), str(scipy), str(archive), str(replay)]
            exec(compile(source.replace(needle, needle + follow), str(driver), "exec"),
                 {"__file__": str(driver), "capture": capture})
        finally:
            sys.argv = previous_argv
        if replay.read_bytes() != baseline_report:
            raise ValueError("REPLAY_BASELINE_MISMATCH")
    assert len(outcomes) == 32
    assert len({(row["radiusArcsec"],row["scenario"],row["tile"],row["heldQuadrant"])
                for row in outcomes}) == 32
    report = dict(schema="BKL046_30DOR_HELD_RING_CONTINUUM_V1", protocolSha256=POLICY_SHA256,
                  baselineReportSha256=policy["continuumReportSha256"], baselineReplayExact=True,
                  rows=outcomes, independentFields=1, nativeExecutions=0, scientificClosures=0,
                  calibratedFluxAccepted=False)
    with output.open("x", encoding="utf-8", newline="\n") as result:
        json.dump(report, result, sort_keys=True, indent=2, allow_nan=False)
        result.write("\n")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))