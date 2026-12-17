"""Replay the three ZTF fields against the uncorrected held P90 baseline."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys
import tempfile


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def once(source, old, new):
    if source.count(old) != 1:
        raise ValueError("Pinned adapter structure differs")
    return source.replace(old, new)


def instrument(source):
    start = source.index("\n    for peak in plan[")
    end = source.index('\n\nif __name__', start)
    return source[:start] + """
    raw = loss(contrasts)
    independent = np.empty_like(contrasts)
    for k in range(4):
        test = sector == k
        coefficients, _, rank, _ = np.linalg.lstsq(design[~test], contrasts[:, ~test].T, rcond=None)
        if rank != design.shape[1]:
            raise ValueError("Independent affine design lost rank")
        independent[:, test] = coefficients.T @ design[test].T
    report_to(output, dict(report, supportQualified=True, visits=visits, arms=arms,
                           uncorrectedP90Dn=raw.tolist(), standaloneP90Dn=loss(contrasts - independent).tolist()))
""" + source[end:]


def ratios(matrix, reference):
    comparison = [(value, ref) for row, baseline in zip(matrix, reference, strict=True)
                  for value, ref in zip(row, baseline, strict=True)]
    if len(comparison) != 24 or min(ref for _, ref in comparison) <= 0:
        raise ValueError("Held comparison matrix differs")
    values = [value / ref for value, ref in comparison]
    return dict(improvements=sum(v < 1 - 1e-10 for v in values), ties=sum(abs(v - 1) <= 1e-10 for v in values),
                degradations=sum(v > 1 + 1e-10 for v in values), medianRatio=median(values),
                rangeRatio=[min(values), max(values)])


def summarize(name, record, prior):
    if not record["supportQualified"] or record["strictCells"] != prior["strictCells"]:
        raise ValueError(f"Frozen support differs: {name}")
    arms = []
    raw, standalone = record["uncorrectedP90Dn"], record["standaloneP90Dn"]
    for row, old in zip(record["arms"], prior["arms"], strict=True):
        if row["multiplier"] != old["multiplier"] or row["p90Dn"] != old["p90Dn"]:
            raise ValueError(f"Frozen prediction differs: {name}")
        arms.append(dict(multiplier=row["multiplier"], p90Dn=row["p90Dn"],
                         versusUncorrected=ratios(row["p90Dn"], raw),
                         versusStandalone=ratios(row["p90Dn"], standalone),
                         amplitudesPassing=[t["peakDn"] for t in old["amplitudes"] if t["allThresholdsMet"]]))
    return dict(field=name, visits=record["visits"], cells=record["strictCells"], correctedReplayExact=True,
                uncorrectedP90Dn=raw, standaloneP90Dn=standalone,
                standaloneVersusUncorrected=ratios(standalone, raw), arms=arms)


def main(h, cygnus_archive, orion, cygnus, joint, robust, runtime, output):
    root = Path(__file__).parent
    authority = "7be86b27e06f67dd7eb4120c8ceb7955083bb14d4045c49c673f7ca706057230"
    plan = json.loads(pinned(root / "protocollo.json", authority))
    pins = plan["sourcePins"]
    orion_script = orion / "misura.py"
    orion_source = pinned(orion_script, pins["orionEngine"]).decode()
    cygnus_script = cygnus / "misura.py"
    cygnus_source = pinned(cygnus_script, pins["cygnusEngine"]).decode()
    marker = '    engine = {"__file__": __file__, "__name__": "cygnus_differential"}'
    cygnus_source = once(cygnus_source, marker, "    source = instrument(source)\n" + marker)
    env_orion = {"__file__": str(orion_script), "__name__": "orion_background"}
    env_cygnus = {"__file__": str(cygnus_script), "__name__": "cygnus_background", "instrument": instrument}
    exec(compile(instrument(orion_source), str(orion_script), "exec"), env_orion)
    exec(compile(cygnus_source, str(cygnus_script), "exec"), env_cygnus)
    scratch_root = Path(tempfile.gettempdir()).resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="bkl046-ztf-p90-", dir=scratch_root) as tmp:
        scratch = Path(tmp).resolve(strict=True)
        if scratch.parent != scratch_root or not scratch.name.startswith("bkl046-ztf-p90-"):
            raise ValueError("Temporary output root differs")
        fr, sr = scratch / "orion.json", scratch / "cygnus.json"
        env_orion["main"](h / "BKL046-MARS-ZTF-notti-indipendenti-20261206", robust, runtime, fr)
        env_cygnus["main"](cygnus_archive, orion, robust, runtime, sr)
        fields = [
            summarize("Orion", json.loads(fr.read_bytes()), json.loads(pinned(orion / "riscontro.json", pins["orionReceipt"]))),
            summarize("Cygnus", json.loads(sr.read_bytes()), json.loads(pinned(cygnus / "riscontro.json", pins["cygnusReceipt"]))),
        ]

    m20 = json.loads(pinned(joint / "riscontro.json", pins["m20JointReceipt"]))
    robust_m20 = json.loads(pinned(robust / "riscontro.json", pins["m20RobustReceipt"]))
    raw, standalone, ols = (m20["p90HeldDn"][k] for k in ("uncorrected", "standalone", "joint"))
    m20_arms = []
    for arm in robust_m20["arms"]:
        p90 = arm["p90Dn"]
        if arm["huberThresholdTrainingScale"] is None:
            if max(abs(x-y) for a,b in zip(p90, ols, strict=True) for x,y in zip(a,b,strict=True)) > 1e-10:
                raise ValueError("M20 OLS baselines differ")
        m20_arms.append(dict(multiplier=arm["huberThresholdTrainingScale"], p90Dn=p90,
                             versusUncorrected=ratios(p90, raw), versusStandalone=ratios(p90, standalone),
                             amplitudesPassing=[4] if arm["passesBothCriteria"] else []))
    fields.append(dict(field="M20", visits=list(dict.fromkeys(visit for pair in m20["visitPairs"] for visit in pair)), cells=m20["cells"],
                       usesArchivedMatrices=True, uncorrectedP90Dn=raw, standaloneP90Dn=standalone,
                       standaloneVersusUncorrected=ratios(standalone, raw), arms=m20_arms))
    report = dict(schema=plan["schema"], protocolSha256=authority, comparisonsPerArmAndField=24, fields=fields,
                  nativeExecutions=0, scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(report, writer, sort_keys=True, indent=2, allow_nan=False)
        writer.write("\n")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
