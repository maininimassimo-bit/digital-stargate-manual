from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re
import sys


BASE = "BKL051-F06-collaudo-minimax-integrato-20261205/collauda.py"
BASE_PIN = "eba525dfbe17f0c5ce90c0bf6ed8df2994975f9bd898f399617d03fe4dd25352"
ROSTER = "BKL051-F06-estensione-controbilanciata-336-20261205/lista-a.csv"
ROSTER_PIN = "263ec43ff4c0ad7c6f3fc05097550a0823715240b1943913396b8b19305da807"
CHAIN = "BKL051-F06-catena-acquisizione-288-20261205/verifica.py"
CHAIN_PIN = "f5e8566d3b900868bf9c9f20b1599337aad3bdc5a878ebc9d1550ff4097fc91f"


def once(text, key, new):
    if text.count(key) != 1:
        raise ValueError(f"Unexpected source anchor: {key}")
    return text.replace(key, new)


def counts(text):
    text = re.sub(r"(?<![\w-])288(?![\w-])", "336", text)
    text = re.sub(r"(?<![\w-])144(?![\w-])", "168", text)
    text = text.replace("_288_V1", "_336_V1").replace("_288_EDGE_", "_336_EDGE_")
    return text


def transform_module(name, text):
    if name not in ("limits", "harness", "combined", "readback", "originals", "trigger"):
        raise ValueError(name)
    out = counts(text)
    if name == "originals":
        out = once(out, 'len(ids)==24, "REVIEW_BLOCK_ORDER"', 'len(ids)==28, "REVIEW_BLOCK_ORDER"')
    if name == "harness":
        out = once(out, 'report["checkedPhysicalPauses"]==48', 'report["checkedPhysicalPauses"]==56')
    return out


def transform_clock(text, old_pin, new_pin):
    text = once(text, old_pin, new_pin)
    text = once(text, '== 24, "REVIEW_BLOCK_COUNT"', '== 28, "REVIEW_BLOCK_COUNT"')
    return counts(text)


def load_chain(root, relative, pin):
    if (relative, pin) != (CHAIN, CHAIN_PIN):
        raise ValueError("Unexpected duration/pauses verifier selection")
    path = root / relative
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError("Duration/pauses verifier differs")
    text = once(counts(raw.decode()), 'accepted==48', 'accepted==56')
    env = {"__file__": str(path), "__name__": "f06_336_pause_fixture"}
    exec(compile(text, str(path), "exec"), env)
    return env


def adapt(text):
    text = once(text, 'roster_pin = "a3bec284926083db7d0b52701453a8d70dec2a51132e95ef7ec8afb39d61ba7e"',
                f'roster_pin = "{ROSTER_PIN}"')
    text = once(text, 'new_roster = "BKL051-F06-ordine-minimax-esclusioni-20261205/candidata-a.csv"',
                f'new_roster = "{ROSTER}"')
    text = once(text, 'return raw.decode("utf-8"), str(path)',
                'return transform_module(name, raw.decode("utf-8")), str(path)')
    text = once(text, "return replace(original, old_pin, roster_pin)",
                "return transform_clock(original, old_pin, roster_pin)")
    text = once(text, "    return limit_load(relative, pin)",
                "    return load_chain(args.root, relative, pin)")
    text = once(text, 'assert report["evidence"]["checkedXisfStreams"] == 288',
                'assert report["evidence"]["checkedXisfStreams"] == 336')
    return text


def main():
    parser = ArgumentParser()
    for name in ("root", "scratch", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    base = args.root / BASE
    raw = base.read_bytes()
    if sha256(raw).hexdigest() != BASE_PIN:
        raise ValueError("Pinned 288 fixture differs")
    legacy = args.root / "BKL051-F06-ordine-minimax-esclusioni-20261205/candidata-a.csv"
    legacy_raw = legacy.read_bytes()
    if sha256(legacy_raw).hexdigest() != "a3bec284926083db7d0b52701453a8d70dec2a51132e95ef7ec8afb39d61ba7e":
        raise ValueError("Previous minimax reference differs")
    actual = adapt(raw.decode())
    actual = once(actual, '"prior_roster":args.root / old_roster, "roster_pin":roster_pin,',
                  '"prior_roster":previous_minimax, "roster_pin":roster_pin,')
    sys.argv = [str(base), str(args.root), str(args.scratch), str(args.output)]
    exec(compile(actual, str(base), "exec"),
         {"transform_module": transform_module, "transform_clock": transform_clock,
          "load_chain": load_chain, "previous_minimax": legacy})
    report = json.loads(args.output.read_bytes())
    proof = report["evidence"]
    if (report["checkedPhysicalDurations"], report["checkedPhysicalPauses"],
        report["checkedCalibrationOpticalDurations"], proof["checkedXisfStreams"],
        proof["checkedRawTriggerEvents"], proof["rosterSha256"]) != (336, 56, 24, 336, 336, ROSTER_PIN):
        raise ValueError("Incomplete 336-pose fixture")
    if len(report["limitRefusals"]) != 4 or report["admissionRequested"] is not False:
        raise ValueError("Unexpected qualification report")
    print(json.dumps({"synthetic": True, "poses": 336, "pauses": 56, "opticalCalibrationDurations": 24,
                      "negativeCases": report["limitRefusals"], "admissionRequested": False}, sort_keys=True))


if __name__ == "__main__":
    main()
