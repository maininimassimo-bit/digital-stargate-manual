"""Transfer a frozen ZTF donor-mask rule across diffuse source morphologies."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

DRIVER = "95d4f419803cda851d282797ba47348d9d07fabfe3f54bb38990702db186d08b"
CONSENSUS_CODE = "caaef4638e612084bf8c517dec3edddec9ca2f4894eabb8a4bf6ffc428e6f02a"
CONSENSUS_REPORT = "b139b5f11bf3ac8ea031169411ae6612b45cf07d6192a6ffea94559f0c5ee5cf"
PROFILES = ("ellipse30", "ellipse120", "circle")
RULES = ("unmasked", "twoOfThree", "threeOfThree")


def pinned(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"{path.name}: pin differs")
    return value


def template(np, x, y, center, width, morphology):
    dx, dy = x-center[0], y-center[1]
    if morphology == "circle":
        u, v = dx/width, dy/width
    else:
        angle = np.deg2rad(30 if morphology == "ellipse30" else 120)
        u = (np.cos(angle)*dx + np.sin(angle)*dy)/180
        v = (-np.sin(angle)*dx + np.cos(angle)*dy)/width
    return np.exp(-.5 * (u*u+v*v))


def helpers(source, previous, runtime, injection, mask, cygnus, donor, work):
    path = donor / "controllo-nullo.py"
    source_text = pinned(path, DRIVER).decode()
    text = source_text[:source_text.index("def measure(")]
    text += source_text[source_text.index("def load_field("):source_text.index("\nfields = {}")]
    env = {"__name__": "instrumented"}
    prior_argv = sys.argv
    try:
        sys.argv = [str(path), *map(str, (source, previous, runtime, injection, mask, cygnus, work/"unused.json"))]
        exec(compile(text, str(path), "exec"), env)
    finally:
        sys.argv = prior_argv
    return env


def count(rows):
    measured = [row for row in rows if row["state"] == "MEASURED"]
    totals = {rule: dict(joint=sum(r["rules"][rule]["joint"] for r in measured),
                         jointAndOffset=sum(r["rules"][rule]["jointAndOffset"] for r in measured))
              for rule in RULES}
    return dict(measured=len(measured), rejected=len(rows)-len(measured), counts=totals)


def evaluate(field, visits, baseline, env, unanimous, reference_rows):
    np = env["np"]
    tools = env["tools"]
    x, y, common, nights, _ = tools["maps"](visits)
    xs, ys = x[common], y[common]
    if len(common) != baseline["commonCells"] or [v[0] for v in visits] != baseline["nightIds"]:
        raise ValueError("Field or support changed")
    design = tools["plane_basis"](xs, ys)
    original = np.asarray([[np.median(n[i][1]) for i in common] for n in nights])
    zero = np.zeros_like(original, dtype=bool)
    masks = (lambda *_: zero, env["env"]["three_night_masks"], unanimous)
    older = [fn(original, design, xs, ys) for fn in masks]
    residual = env["env"]["residual"]
    results = {}
    seen = set()
    for profile in PROFILES:
        rows = []
        for key, case in baseline["cases"].items():
            center = case["centerXY"]
            width = int(key.split("/")[-1].removesuffix("px"))
            expected = template(np, xs, ys, center, width, profile)
            full = template(np, x, y, center, width, profile)
            ap, full_ap = (v >= np.exp(-2.) for v in (expected, full))
            coverage = float(expected[ap].sum()/full[full_ap].sum()) if full_ap.any() else 0.
            for amp in tools["AMPLITUDES"]:
                label = str(amp)
                if ap.sum() < 4:
                    rows.extend(dict(positionWidth=key, amplitude=label, night=visit[0],
                                     state="APERTURE_SUPPORT_INSUFFICIENT", cells=int(ap.sum()),
                                     templateCoverage=coverage) for visit in visits)
                    continue
                injected = np.asarray([[np.median(raw + amp*template(np, *xy, center, width, profile))
                                        for xy, raw in (n[i] for i in common)] for n in nights])
                actual = injected-original
                if actual.min() < -1e-10 or actual.max() > amp+1e-10:
                    raise ValueError("Median increment violates bounds")
                newer = [fn(injected, design, xs, ys) for fn in masks]
                for hold, visit in enumerate(visits):
                    signals = {}
                    increment = actual[hold, ap]
                    for rule, before, after in zip(RULES, older, newer, strict=True):
                        blank = residual(original[hold], design, after[hold])
                        base = residual(original[hold], design, before[hold])
                        filtered = residual(actual[hold], design, after[hold])
                        if blank is None or base is None or filtered is None:
                            break
                        offset = float((blank-base)[ap].sum()/increment.sum())
                        flux = float(filtered[ap].sum()/increment.sum())
                        l2 = float(np.linalg.norm(filtered[ap]-increment)/np.linalg.norm(increment))
                        joint = abs(flux-1) <= .05 and l2 <= .05
                        signals[rule] = dict(offset=offset, flux=flux, l2=l2, joint=joint,
                                             jointAndOffset=joint and abs(offset) <= .05)
                    state = "MEASURED" if len(signals) == len(RULES) else "TRAINING_SUPPORT_INSUFFICIENT"
                    row = dict(positionWidth=key, amplitude=label, night=visit[0], cells=int(ap.sum()),
                               templateCoverage=coverage, state=state, rules=signals)
                    rows.append(row)
                    if profile == "ellipse30" and state == "MEASURED":
                        index = key, label, visit[0]
                        ref = reference_rows[index]
                        seen.add(index)
                        for rule in RULES[1:]:
                            for metric in ("offset", "flux", "l2"):
                                if abs(signals[rule][metric]-ref["modes"][rule][metric]) > 1e-12:
                                    raise ValueError("Original shape did not replay")
        results[profile] = dict(rows=rows, **count(rows))
    if seen != set(reference_rows):
        raise ValueError("Original comparison roster did not replay")
    prior = {(r["positionWidth"], r["amplitude"], r["night"]): r for r in results["ellipse30"]["rows"]}
    matches = {}
    for profile in PROFILES[1:]:
        paired = []
        for row in results[profile]["rows"]:
            a = prior[row["positionWidth"], row["amplitude"], row["night"]]
            if a["state"] == row["state"] == "MEASURED":
                paired.append((a, row))
        matches[profile] = dict(paired=len(paired), transitions={rule: dict(Counter(
            ("pass" if a["rules"][rule]["jointAndOffset"] else "fail") +
            ("ToPass" if b["rules"][rule]["jointAndOffset"] else "ToFail") for a,b in paired))
            for rule in RULES})
    return dict(profiles=results, matchedToOriginal=matches)


def main(source, previous, runtime, injection, mask, cygnus, donor, consensus, work):
    env = helpers(source, previous, runtime, injection, mask, cygnus, donor, work)
    py = consensus / "accordo.py"
    pinned(py, CONSENSUS_CODE)
    unanimous = runpy.run_path(str(py))["new_rule"](env["np"], mask / "maschera.py")
    prior = json.loads(pinned(consensus / "riscontro.json", CONSENSUS_REPORT))
    tool = env["tools"]
    results = {}
    for field in ("Orion", "M20", "Cygnus"):
        external = field == "Cygnus"
        acquisition = env["third_acq"] if external else tool["acquisition"]
        visits = env["load_field"](cygnus if external else source, field, acquisition)
        base = env["third"]["baselineInjections"] if external else env["env"]["baseline"]["fields"][field]
        ref = {(r["profile"], r["amplitude"], r["night"]): r for r in prior["fields"][field]["rows"]}
        results[field] = evaluate(field, visits, base, env, unanimous, ref)
    return dict(schema="BKL046_ZTF_DIFFUSE_DONOR_MASK_MORPHOLOGY_TRANSFER_V1", fields=results,
                originalMorphologyReplayed=True, heldCohortsFixed=True, nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    print(json.dumps(main(*(Path(k) for k in sys.argv[1:])), indent=2, sort_keys=True, allow_nan=False))
