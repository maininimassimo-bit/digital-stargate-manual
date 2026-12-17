"""Test donor-width dependent differential zeropoints on disjoint isolated stars."""
from collections import defaultdict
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
        raise ValueError("Frozen instrumentation boundary differs")
    return source.replace(old, new)


def main(both, donor, *tail):
    *inputs, output = tail
    root = Path(__file__).parent
    authority = "1a15c61be6e4135ad4b0bf8b1790fa56f2f80d578d568055459ac6898da55ca1"
    plan = json.loads(pinned(root / "protocollo.json", authority))
    engine = both / "misura.py"
    source = pinned(engine, plan["bothEngine"]).decode()
    expected = json.loads(pinned(both / "riscontro.json", plan["bothReceipt"]))
    frozen_widths = json.loads(pinned(donor / "riscontro.json", plan["widthReceipt"]))
    states = {}

    def record_calibrators(state):
        if states:
            raise ValueError("Repeated isolated calibration state")
        states.update(state)

    token = '    functions = {"__file__": str(engine), "__name__": "both_components"}'
    injected = '''    checkpoint = "    assert json.loads(donor_replay.read_bytes()) == expected_donors and len(donor_state)==10"
    if changed.count(checkpoint) != 1:
        raise ValueError("Calibrator collection boundary differs")
    changed = changed.replace(checkpoint, checkpoint + "\\n    record_calibrators(donor_state)")
    functions = {"__file__": str(engine), "__name__": "both_components", "record_calibrators": record_calibrators}'''
    source = once(source, token, injected)
    module = dict(__file__=str(engine), __name__="calibration_replay", record_calibrators=record_calibrators)
    exec(compile(source, str(engine), "exec"), module)
    temp_root = Path(tempfile.gettempdir()).resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="bkl046-psf-differential-zero-", dir=temp_root) as tmp:
        scratch = Path(tmp).resolve(strict=True)
        if scratch.parent != temp_root or not scratch.name.startswith("bkl046-psf-differential-zero-"):
            raise ValueError("Temporary output root differs")
        replay = scratch / "replay.json"
        module["main"](donor, *inputs, replay)
        if json.loads(replay.read_bytes()) != expected:
            raise ValueError("Prior two-component receipt did not reproduce")
    target_ids = {row["faint"] for row in expected["observations"]}
    # The donor engine has already verified disjointness from both pair members.
    if len(states) != 10 or len(target_ids) != 29 or any(target_ids.intersection(state) for state in states.values()):
        raise ValueError("Calibrator/target support differs")
    widths = {(row["faint"], row["visit"]): row for row in frozen_widths["stamps"]}
    if len(widths) != 287 or expected["commonStamps"] != 287:
        raise ValueError("Target support differs")
    offsets = {}
    diagnostics = []
    for visit, stars in sorted(states.items()):
        identifiers = sorted(stars)
        if len(identifiers) < plan["minimumControlStars"]:
            raise ValueError("Too few isolated controls")
        roster = sorted(stars[identifiers[0]][1])
        if any(sorted(stars[ident][1]) != roster for ident in identifiers):
            raise ValueError("Width control cohorts differ")
        for width in roster:
            differences = [stars[ident][1][1]["mag"] - stars[ident][1][width]["mag"] for ident in identifiers]
            shift = median(differences)
            offsets[visit, width] = shift
            diagnostics.append(dict(visit=visit, width=width, controls=len(identifiers), shiftMag=shift,
                                    madMag=median(abs(x - shift) for x in differences)))
    cases = []
    for row in expected["observations"]:
        visit = row["visit"]
        width_record = widths[row["faint"], visit]["models"]
        response = {}
        for role, metrics in row["metrics"].items():
            width = width_record[role]["width"]
            shift = offsets[visit, width]
            if role == "nominal" and shift != 0:
                raise ValueError("Nominal PSF reference moved")
            response[role] = dict(width=width, shiftMag=shift, commonZeroFaint=metrics["faint"],
                                  recalibratedFaint=metrics["faint"] + shift, commonZeroTotal=metrics["total"],
                                  recalibratedTotal=metrics["total"] + shift, contrast=metrics["contrast"])
        cases.append(dict(faint=row["faint"], visit=visit, separationArcsec=row["separationArcsec"], models=response))

    strata = []
    for index, (low, high) in enumerate(plan["strataArcsec"]):
        grouped = defaultdict(list)
        for row in cases:
            if low <= row["separationArcsec"] < high or (index == len(plan["strataArcsec"])-1 and row["separationArcsec"] == high):
                grouped[row["faint"]].append(row)
        arms = {}
        for role in ("global", "local"):
            outcomes = {}
            for mode in ("commonZero", "recalibrated"):
                for endpoint in ("Faint", "Total"):
                    field = mode + endpoint
                    samples = []
                    for faint, rows in sorted(grouped.items()):
                        before = median(abs(row["models"]["nominal"][field]) for row in rows)
                        after = median(abs(row["models"][role][field]) for row in rows)
                        samples.append(dict(faint=faint, deltaMag=after - before))
                    changes = [r["deltaMag"] for r in samples]
                    outcomes[field] = dict(medianDeltaMag=median(changes), improved=sum(v < -1e-10 for v in changes),
                                           worsened=sum(v > 1e-10 for v in changes), pairDeltas=samples)
            arms[role] = outcomes
        strata.append(dict(separationArcsec=[low, high], pairs=len(grouped), arms=arms))
    report = dict(schema=plan["schema"], protocolSha256=authority, priorReplayExact=True, targets=len(cases),
                  controlCohorts=diagnostics, strata=strata, observations=cases, absoluteFluxQualified=False,
                  nativeExecutions=0, scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(report, writer, sort_keys=True, indent=2, allow_nan=False)
        writer.write("\n")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
