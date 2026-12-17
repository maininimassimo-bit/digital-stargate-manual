"""Compare two-of-three and unanimous donor masks on frozen ZTF injections."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

SHAPE_CODE = "38dc2751a540b8cd7705789eb475dab6f620bdc87aeb30f5545e67c931a24b25"
SHAPE_REPORT = "c6d22c55c4c261dec32b1851f5dc294e3b2bf455b599b3db0007b4a48cf968fb"
MASK_CODE = "a752a5529011ba4c84ac100fecc316bcdbdfab06ade54b1edc89edf3310c561e"
SITE = "                                no_injection[hold], result, benchmark, residual, np)"
CALL = """
                compare_consensus(field, key, label, visits[hold][0], hold, original, injected,
                                  design, xs, ys, aperture, starting[hold], night_mask,
                                  benchmark, mask_for, residual, np)"""


def pinned(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"{path.name}: pin differs")
    return value


def new_rule(np, path):
    raw = pinned(path, MASK_CODE).decode()
    source = raw[raw.index("def three_night_masks("):raw.index("def residual(")]
    constraint = ".sum(axis=0) >= 2"
    if source.count(constraint) != 1:
        raise ValueError("Unexpected donor agreement rule")
    context = {"np": np}
    exec(compile(source.replace(constraint, ".sum(axis=0) == 3"), str(path), "exec"), context)
    return context["three_night_masks"]


def main(source, previous, runtime, injection, mask, cygnus, donor, attribution, work, shape):
    path = shape / "forma.py"
    text = pinned(path, SHAPE_CODE).decode()
    if text.count(SITE) != 1 or text.count('env = {"__name__": "instrumented", "compare_profile": record, "missing_fields": missing}') != 1:
        raise ValueError("Unexpected pairwise shape driver")
    original_shape = json.loads(pinned(shape / "riscontro-completo.json", SHAPE_REPORT))
    prior = {(field, r["profile"], r["amplitude"], r["night"]): r
             for field, info in original_shape["fields"].items() for r in info["rows"]}
    observed = {}
    cache = {}
    unanimous = None

    def examine(field, profile, amp, night, hold, original, injected, basis, x, y, ap,
                old, updated, benchmark, mask_for, residual, np):
        nonlocal unanimous
        key = field, profile, amp, night
        original_record = prior[key]
        if key in observed or ap.sum() != original_record["apertureCells"]:
            raise ValueError("Duplicate or mismatched aperture")
        if unanimous is None:
            unanimous = new_rule(np, mask / "maschera.py")
        if key[:3] not in cache:
            cache[key[:3]] = (unanimous(original, basis, x, y), unanimous(injected, basis, x, y))
        start, new = (v[hold] for v in cache[key[:3]])
        if np.any(start & ~old) or np.any(new & ~updated):
            raise ValueError("Unanimity is not a subset of the original mask")
        held_only = injected.copy()
        held_only[hold] = original[hold]
        if not np.array_equal(new, unanimous(held_only, basis, x, y)[hold]):
            raise ValueError("Held night changed unanimous mask")
        actual = (injected-original)[hold]
        metrics = {}
        for label, before, after in (("twoOfThree", old, updated), ("threeOfThree", start, new)):
            blank = residual(original[hold], basis, after)
            baseline = residual(original[hold], basis, before)
            signal = residual(actual, basis, after)
            if blank is None or baseline is None or signal is None:
                metrics[label] = dict(state="TRAINING_SUPPORT_INSUFFICIENT")
                continue
            offset = float((blank-baseline)[ap].sum()/benchmark)
            flux = float(signal[ap].sum()/benchmark)
            l2 = float(np.linalg.norm((signal-actual)[ap])/np.linalg.norm(actual[ap]))
            if label == "twoOfThree":
                original_mode = original_record["modes"]["signalOnlyAdaptive"]
                if abs(flux-original_mode["flux"]) > 1e-12 or abs(l2-original_mode["l2"]) > 1e-12:
                    raise ValueError("Original shape metrics changed")
            joint = abs(flux-1) <= .05 and l2 <= .05
            metrics[label] = dict(state="MEASURED", offset=offset, flux=flux, l2=l2, jointPass=joint,
                                  jointAndOffsetPass=joint and abs(offset) <= .05,
                                  changedMaskCells=int((before!=after).sum()))
        observed[key] = dict(profile=profile, amplitude=amp, night=night, modes=metrics)

    call_env = ', "compare_consensus": examine}'
    modified = text.replace(SITE, SITE + CALL)
    modified = modified.replace('"missing_fields": missing}', '"missing_fields": missing' + call_env)
    env = {"__name__": "instrumented", "examine": examine}
    exec(compile(modified, str(path), "exec"), env)
    replayed = env["main"](source, previous, runtime, injection, mask, cygnus, donor, attribution, work)
    if replayed != original_shape or set(prior) != set(observed):
        raise ValueError("Frozen shape evaluation changed")

    fields = {}
    for field in original_shape["fields"]:
        rows = [r for key, r in sorted(observed.items()) if key[0] == field]
        paired = [r["modes"] for r in rows if all(m["state"] == "MEASURED" for m in r["modes"].values())]
        np = sys.modules["numpy"]
        counts = {}
        for label in ("twoOfThree", "threeOfThree"):
            values = [r[label] for r in paired]
            counts[label] = dict(jointPass=sum(v["jointPass"] for v in values),
                jointAndOffsetPass=sum(v["jointAndOffsetPass"] for v in values),
                absoluteOffsetP90=float(np.quantile([abs(v["offset"]) for v in values], .9)),
                maxAbsoluteOffset=max(abs(v["offset"]) for v in values))
        transitions = Counter(("pass" if r["twoOfThree"]["jointPass"] else "fail") +
                              ("ToPass" if r["threeOfThree"]["jointPass"] else "ToFail") for r in paired)
        a = np.array([abs(v["twoOfThree"]["offset"]) for v in paired])
        b = np.array([abs(v["threeOfThree"]["offset"]) for v in paired])
        fields[field] = dict(rows=rows, paired=len(paired), missingPair=len(rows)-len(paired), counts=counts,
            offsetComparedToTwoOfThree=dict(lower=int((b-a < -1e-12).sum()),
                higher=int((b-a > 1e-12).sum()), unchanged=int((abs(b-a) <= 1e-12).sum())),
            jointTransitions=dict(transitions), priorRejected=original_shape["fields"][field]["rejected"])
    return dict(schema="BKL046_ZTF_DIFFUSE_DONOR_UNANIMITY_V1", fields=fields,
                originalShapeReplayed=True, heldNightDoesNotAffectUnanimousMask=True,
                unanimitySubsetVerified=True, nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    print(json.dumps(main(*(Path(k) for k in sys.argv[1:])), indent=2, sort_keys=True, allow_nan=False))
