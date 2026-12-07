"""Decompose ZTF diffuse flux retention into signal and donor-mask response."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

MASK = "a76113de2b4df22ddc01e21bb9f9b6ab43295c708b12ac54d7cf4d3b3b50d7de"
DONOR = "8b42ccd64e5bb77439f55da515309a161c75c8c3f71b9112d75eb17f3cdb1e97"
CYGNUS = "c51bddaf9489059b5bb5e4fd68ed6b3ca7190359063e44b9090026a0168d981c"


def read(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return json.loads(value)


def sign(x):
    return int(x > 1e-12) - int(x < -1e-12)


def classify(a, b):
    before, after = abs(1-a) <= .05, abs(1-b) <= .05
    return ("pass" if before else "fail") + ("ToPass" if after else "ToFail")


def attribute(masks, donor, cygnus):
    if (donor["pins"]["maskResult"] != MASK or donor["pins"]["cygnusResult"] != CYGNUS
            or not donor["heldNightReceivesNoInjection"]
            or not donor["counterfactualSameFilamentUsedOnlyForScaling"]
            or not donor["supportDqFixedForAllComparisons"]
            or not masks["usesNoHeldNightIntensitiesForMask"] or not masks["usesCommonDqFromAllNights"]):
        raise ValueError("Counterfactual inputs are not identical")
    mask_fields = {**masks["fields"], "Cygnus": cygnus["crossNightMasks"]}
    result = {}
    for field, a in mask_fields.items():
        b = donor["fields"][field]
        if (a["nightIds"] != b["nightIds"] or a["commonCells"] != b["commonCells"]
                or set(a["cases"]) != set(b["cases"])):
            raise ValueError("Changed field or night support")
        measured = []
        refused = Counter()
        for profile in a["cases"]:
            if set(a["cases"][profile]) != set(b["cases"][profile]):
                raise ValueError("Different amplitudes")
            for amplitude, baseline in a["cases"][profile].items():
                alt = b["cases"][profile][amplitude]
                if baseline["state"] != alt["state"]:
                    raise ValueError("Different admission state")
                if baseline["state"] != "MEASURED":
                    refused[baseline["state"]] += len(a["nightIds"])
                    continue
                for night, old, new in zip(a["nightIds"], baseline["perNight"], alt["perNight"], strict=True):
                    if old["state"] != "MEASURED" or new["state"] != "MEASURED":
                        refused[old["state"], new["state"]] += 1
                        continue
                    newly_masked = old["newlyMaskedCellsInsideTruth"] + old["newlyMaskedCellsOutsideTruth"]
                    if (newly_masked + old["removedMaskCells"] != new["changedMaskCells"]
                            or old["baselineMaskCells"] + newly_masked - old["removedMaskCells"] != old["injectedMaskCells"]
                            or new["frozenMaskSpuriousLevelDn"] != 0.):
                        raise ValueError("Inconsistent donor mask")
                    apparent = old["adaptiveFluxRatio"]
                    fixed = old["frozenOriginalMaskFluxRatio"]
                    offset = new["apertureSpuriousFractionOfCounterfactualSignal"]
                    signal = apparent - offset
                    interaction = signal - fixed
                    if abs((offset + interaction) - old["maskChangeContribution"]) > 1e-12:
                        raise ValueError("Attribution does not reconcile the prior change")
                    measured.append(dict(profile=profile, amplitude=amplitude, night=night,
                        fixedOriginalMask=fixed, apparentAdaptive=apparent,
                        signalOnlyAdaptive=signal, donorMaskOffset=offset, maskSignalInteraction=interaction,
                        apertureCells=new["apertureCells"], changedMaskCells=new["changedMaskCells"]))
        counts = Counter(classify(row["apparentAdaptive"], row["signalOnlyAdaptive"]) for row in measured)
        changed = [row for row in measured if row["changedMaskCells"]]
        reversals = [row for row in changed if sign(row["apparentAdaptive"] - row["fixedOriginalMask"])
                     * sign(row["maskSignalInteraction"]) < 0]
        if any(abs(row["donorMaskOffset"]) > 1e-12 or abs(row["maskSignalInteraction"]) > 1e-12 for row in measured
               if not row["changedMaskCells"]):
            raise ValueError("Unchanged mask must have zero response")
        result[field] = dict(nights=a["nightIds"], rows=measured, measured=len(measured),
            changedMasks=len(changed), rejected={str(k): v for k, v in refused.items()},
            directionReversals=len(reversals), fluxDecisionTransitions=dict(counts),
            largestAbsoluteDonorMaskFraction=max(abs(row["donorMaskOffset"]) for row in measured))
    return dict(schema="BKL046_ZTF_DIFFUSE_DONOR_MASK_ATTRIBUTION_V1", fields=result,
                appliesFluxThresholdOnly=True, fluxErrorThreshold=.05,
                nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    paths = map(Path, sys.argv[1:])
    reports = [read(path, digest) for path, digest in zip(paths, (MASK, DONOR, CYGNUS), strict=True)]
    print(json.dumps(attribute(*reports), indent=2, sort_keys=True, allow_nan=False))
