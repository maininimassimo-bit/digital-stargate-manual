"""Replay the masked-flux experiment and evaluate the complementary DQ cohort."""
from hashlib import sha256
import json
from pathlib import Path
import sys


SOURCE_SHA = "3c1b105a0fd9c7ac0b11b1a69e3fdf4cddfcc4d75c4638c8e40b3cc1eb16a94c"
RECEIPT_SHA = "ca7ef861d05af706ca9608092b09e59cc57b0a79014dfc7cee9e2675c138527e"
GROUPS = ("no_unique_footprint_both_2006", "centroids_in_0_of_2", "centroids_in_1_of_2")


def pinned(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Different input {path.name}")
    return raw


def complementary(np, scope, template, methods, fit, metrics):
    states = scope["STATES"]
    groups = {name: {"candidates": 0, "shortFitRefused": 0, "longFitRefused": 0, "ratios": []}
              for name in GROUPS}
    for (index, _), stamp in sorted(scope["LONG"].items()):
        if stamp is None or states[0][index] != "QUALITY" or np.bitwise_or.reduce(stamp["dq"]) != 4096:
            continue
        first, second = states[1][index], states[2][index]
        measured = int(first == "MEASURED") + int(second == "MEASURED")
        if measured == 2:
            continue
        absent = any(status in ("OUTSIDE", "MULTIPLE_CHIPS") for status in (first, second))
        name = GROUPS[0] if absent else f"centroids_in_{measured}_of_2"
        row = groups[name]
        row["candidates"] += 1
        short = scope["SHORT"][index]
        if short is None:
            row["shortFitRefused"] += 1
            continue
        a = fit(np, template, methods, short, short["dq"] == 0)
        b = fit(np, template, methods, stamp, stamp["dq"] == 0)
        row["shortFitRefused"] += int(a is None)
        row["longFitRefused"] += int(b is None)
        if a is not None and b is not None:
            row["ratios"].append(b / a / 18 - 1)

    candidates = sum(row["candidates"] for row in groups.values())
    if candidates != 66:
        raise ValueError(f"Complementary size differs: {candidates}")
    pooled = []
    for row in groups.values():
        ratios = row.pop("ratios")
        row["measured"] = len(ratios)
        row["rate90Over5MinusOne"] = metrics(np, ratios)
        pooled.extend(ratios)
    return {"candidates": candidates, "measured": len(pooled),
            "rate90Over5MinusOne": metrics(np, pooled), "groups": groups}


def run_record(source, receipt, inputs, scratch):
    code = pinned(source, SOURCE_SHA).decode()
    baseline = json.loads(pinned(receipt, RECEIPT_SHA))
    marker = '    with output.open("x", encoding="utf-8", newline="\\n") as stream:'
    if code.count(marker) != 1:
        raise ValueError("Historical output changed")
    hook = "    MORE.update(complementary(np, scope, template, methods, fit, metrics))\n"
    code = code.replace(marker, hook + marker)
    env = {"__name__": "pinned_mask_experiment", "__file__": str(source), "MORE": {},
           "complementary": complementary}
    exec(compile(code, str(source), "exec"), env)
    env["main"](*inputs, scratch)
    if json.loads(scratch.read_bytes()) != baseline:
        raise ValueError("Baseline results did not reproduce")
    return {
        "schema": "BKL046_NGC6341_MASKED_EPSF_COMPLEMENTARY_COHORT_V1",
        "sourceSha256": SOURCE_SHA,
        "receiptSha256": RECEIPT_SHA,
        "baselineReproduced": True,
        "previous": {"candidates": baseline["naturalCandidates"],
                     "measured": baseline["naturalAccepted"],
                     "rate90Over5MinusOne": baseline["naturalRate90Over5MinusOne"]},
        "complementary": env["MORE"],
        "absoluteFluxVerified": False,
        "nativeExecutions": 0,
        "scientificClosures": 0,
    }


if __name__ == "__main__":
    source, receipt, *inputs, scratch, output = map(Path, sys.argv[1:])
    record = run_record(source, receipt, inputs, scratch)
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(record, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")
