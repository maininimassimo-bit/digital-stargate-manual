"""Apply the already frozen Cygnus and Orion scalar offsets to fixed-width M20 fits."""
from collections import defaultdict
from hashlib import sha256
import json
from math import log10
from pathlib import Path
from statistics import median
import sys
import tempfile

OBS = "fe6ae786aa8f8d09c35a13d3bb0be2985509445b66a3ee95938897224bdb4935"
OBS_CODE = "a4410e8e8ae9a3e9ed4aa8934e49930dad9ea1f6adb655cb842b1fa600714066"
MODEL_CODE = "91cb1ed51491badf6c980d44d52b399a2ab63fafbda79b25aa5be892b5d06789"
PS1 = "5e95a8d5302e6e52f7624ee6d81a95a8642df6f73e445d71920841b31d568ffc"
OFFSETS = "af7774993c69efcbcBca5b33c4a4ccd5ce01bec40206fc9527c1a5011759de01".lower()
WIDTHS = (0.9, 1, 1.1)
STRATA = ((2, 6), (2, 3), (3, 4.5), (4.5, 6))


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Hash mismatch: {path}")
    return raw


def inject(source, old, new):
    if source.count(old) != 1:
        raise ValueError("Pinned boundary changed")
    return source.replace(old, new)


def total(faint, bright):
    return -2.5 * log10(10**(-0.4 * faint) + 10**(-0.4 * bright))


def evaluate_group(rows, donor, before):
    grouped = defaultdict(list)
    for row in rows:
        grouped[row["id"]].append(row)
    changes = [median(abs(r["residuals"][donor]) for r in group)
               - median(abs(r["residuals"][before]) for r in group)
               for group in grouped.values()]
    return dict(pairs=len(changes), improved=sum(v < -1e-10 for v in changes),
                worsened=sum(v > 1e-10 for v in changes), medianDelta=median(changes))


def main(observed, donor_model, ps1_path, external, *tail):
    *inputs, output = tail
    refs = json.loads(checked(observed / "riscontro.json", OBS))
    ps1 = json.loads(checked(ps1_path, PS1))
    incoming = json.loads(checked(external, OFFSETS))
    offsets = {w: {r["donor"]: r["externalShift"] for r in incoming["comparisons"] if r["width"] == w}
               for w in (0.9, 1.1)}
    if any(v.keys() != {"Cigno", "Orione"} for v in offsets.values()):
        raise ValueError("Missing external offsets")
    model = checked(donor_model / "misura.py", MODEL_CODE).decode()
    marker = 'return dict(status="OK",width=factor,rms=float(np.sqrt(np.mean((pixels-design @ coef)**2))),'
    model = inject(model, marker, marker + '\n                bright=float(zp-2.5*np.log10(float(coef[1]))) if coef[1]>0 else None,')
    scope = dict(__name__="fixed_width")
    exec(compile(model, str(donor_model / "misura.py"), "exec"), scope)
    fit = scope["fit_width"]
    fits = {}

    def capture(q, row, visit, cols, pixels, support, x, y, centers, origin, empirical):
        relative = q["np"].stack([x, y], axis=-1) - centers
        patches = [q["np"].ix_(cy-origin[1]+q["axis"], cx-origin[0]+q["axis"]) for cx, cy in centers]
        fits[visit["ref"], row["faint"]] = {
            w: fit(q, w, cols, pixels, support, patches, relative, empirical, visit["zpMag"]) for w in WIDTHS
        }

    source = checked(observed / "verifica.py", OBS_CODE).decode()
    anchor = "    one = np.linalg.pinv(cols[:, [0, 2, 3, 4]])"
    source = inject(source, anchor, "    capture(q,row,visit,cols,pixels,support,x,y,centers,lo,empirical)\n" + anchor)
    scope = dict(__name__="frozen_pairs", __file__=str(observed / "verifica.py"), capture=capture)
    exec(compile(source, str(observed / "verifica.py"), "exec"), scope)
    with tempfile.TemporaryDirectory(prefix="bkl046-m20-external-zero-") as tmp:
        result = Path(tmp) / "baseline.json"
        scope["main"]([str(x) for x in inputs], result)
        if json.loads(result.read_bytes()) != refs:
            raise ValueError("Frozen pair receipt differs")
    rows = []
    rejected = []
    for visit, cases in sorted(refs["fits"].items()):
        z = ps1["zeroPoints"][visit]["offset"]
        for pair, before in zip(refs["candidates"], cases, strict=True):
            ident = pair["faint"]
            if before["status"] != "OK":
                rejected.append(dict(visit=visit, id=ident, reason=before["status"]))
                continue
            fits_here = fits[visit, ident]
            nominal = fits_here[1]
            if nominal["faintMagnitude"] != before["faintJointMag"] or nominal["bright"] != before["brightJointMag"]:
                raise ValueError("Nominal two-component fit differs")
            if any(f["status"] != "OK" or None in (f["faintMagnitude"], f["bright"]) for f in fits_here.values()):
                rejected.append(dict(visit=visit, id=ident, reason="WIDTH_SUPPORT"))
                continue
            cat_total = total(*pair["magnitudes"])
            errors = {w: total(f["faintMagnitude"], f["bright"]) + z - cat_total for w, f in fits_here.items()}
            for w in offsets:
                rows.append(dict(visit=visit, id=ident, separation=pair["separation"], width=w,
                                 residuals=dict(nominal=errors[1], common=errors[w],
                                                **{d: errors[w] + shift for d, shift in offsets[w].items()})))
    support = defaultdict(set)
    for r in rows:
        support[r["id"]].add(r["visit"])
    complete = {ident for ident, visits in support.items() if len(visits) == 10}
    strata = []
    for low, high in STRATA:
        arms = []
        for w in offsets:
            selected = [r for r in rows if r["width"] == w and r["id"] in complete
                        and (low <= r["separation"] < high or high == 6 and r["separation"] == high)]
            arms.append(dict(width=w, summaries={d: {b: evaluate_group(selected, d, b) for b in ("nominal", "common")}
                                                 for d in offsets[w]}))
        strata.append(dict(bounds=[low, high], arms=arms))
    counts = [s["arms"][0]["summaries"]["Cigno"]["nominal"]["pairs"] for s in strata]
    record = dict(schema="BKL046_ZTF_M20_EXTERNAL_FIXED_WIDTH_V1",
                  sourceSha256=OBS, donorSourceSha256=OFFSETS, offsets=offsets,
                  completePairs=len(complete), strataCounts=counts[1:],
                  coverageFloorMet=counts[0]>=12 and min(counts[1:])>=3,
                  reportedWidths=sorted(offsets), strata=strata, measurements=rows, missing=rejected,
                  priorFitsExact=True, crossFieldQualified=False, absoluteFluxQualified=False, nativeExecutions=0)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(record, writer, sort_keys=True, indent=2, allow_nan=False)
        writer.write("\n")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
