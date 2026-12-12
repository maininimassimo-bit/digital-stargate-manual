from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys


SOURCE = "BKL051-F06-provenienza-temporale-288-20261205"
LEGACY = "BKL051-F06-provenienza-temporale-posa-20261204"
ROSTER = "BKL051-F06-estensione-controbilanciata-336-20261205/lista-a.csv"
ROSTER_PIN = "263ec43ff4c0ad7c6f3fc05097550a0823715240b1943913396b8b19305da807"
PINS = {
    f"{SOURCE}/verifica.py": "7687147c23d69514464f1e890612ccc7ac6d93592cf0f1d9c6c42fffcf1b25bb",
    f"{SOURCE}/collauda.py": "e880756bd368934bd1263843f87b3c49c46907a349423c66c1b46eb167fc5dc3",
    f"{LEGACY}/collauda.py": "8782a560c0ce97414aa823c2ad8feef2f2f4eec552750352343cd069de6b93d2",
    f"{LEGACY}/verifica-edge.py": "292b9d24c119a85281a7949f6569c40e423e6e7edc8b27485430228ee4d09dfe",
    ROSTER: ROSTER_PIN,
}


def replace(ours, old, updated):
    if ours.count(old) != 1:
        raise ValueError(f"Unexpected source anchor: {old}")
    return ours.replace(old, updated)


def main():
    parser = ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    pinned = {}
    for filename, pin in PINS.items():
        raw = (args.root / filename).read_bytes()
        if sha256(raw).hexdigest() != pin:
            raise ValueError(f"Unexpected input: {filename}")
        pinned[filename] = raw.decode("utf-8")
    verifier = pinned[f"{SOURCE}/verifica.py"]
    verifier = replace(verifier, "19de610a4a0ce8e9e785bf09089d729a62102e01b19f7b4381fc18451f688fbb",
                       ROSTER_PIN)
    verifier = replace(verifier, '== 24, "REVIEW_BLOCK_COUNT"', '== 28, "REVIEW_BLOCK_COUNT"')
    verifier = replace(verifier, '== 144, "REVIEW_SLOT_COUNT"', '== 168, "REVIEW_SLOT_COUNT"')
    verifier = verifier.replace("_REVIEW_288_", "_REVIEW_336_").replace("_288_EDGE_", "_336_EDGE_")
    source_path = args.root / SOURCE / "verifica.py"
    scope = {"__file__": str(source_path), "__name__": "f06_clock_336"}
    exec(compile(verifier, str(source_path), "exec"), scope)

    previous = args.root / "BKL051-F06-ordine-minimax-esclusioni-20261205/candidata-a.csv"
    previous_raw = previous.read_bytes()
    if sha256(previous_raw).hexdigest() != "a3bec284926083db7d0b52701453a8d70dec2a51132e95ef7ec8afb39d61ba7e":
        raise ValueError("Historical 288-pose roster differs")
    try:
        scope["validate"](args.root / LEGACY / "verifica-edge.py", previous_raw, b"[]", b"{}",
                          tolerance_us=1000, rate_error_ppm=4)
    except ValueError as exc:
        if str(exc) != "REVIEW_ROSTER_PIN":
            raise
    else:
        raise ValueError("Historical 288-pose roster accepted")

    harness = pinned[f"{SOURCE}/collauda.py"]
    harness = replace(harness, "module = runpy.run_path(str(module_path))", "module = bound_module")
    harness = replace(harness, '["frames"][120].update(reviewOrder=97)',
                       '["frames"][144].update(reviewOrder=121)')
    harness = replace(harness, '["frames"][96].update(canonicalBlockSequence=17)',
                       '["frames"][120].update(canonicalBlockSequence=17)')
    harness = replace(harness, '["frames"].pop(96)', '["frames"].pop(120)')
    harness = replace(harness, "BKL051_F06_REVIEW_288_EDGE_TEST_V1", "BKL051_F06_REVIEW_336_EDGE_TEST_V1")
    path = args.root / SOURCE / "collauda.py"
    sys.argv = [str(path), str(source_path), str(args.root / LEGACY / "verifica-edge.py"),
                str(args.root / LEGACY / "collauda.py"), str(args.root / ROSTER), str(args.output)]
    exec(compile(harness, str(path), "exec"), {"bound_module": scope})
    report = json.loads(args.output.read_bytes())
    for session in report["result"]["sessions"]:
        if (session["checkedFrames"], session["checkedPriorToFirstGaps"]) != (168, 28):
            raise ValueError("Positive fixture coverage differs")
    if len(report["refusals"]) != 17:
        raise ValueError("Incomplete negative fixture coverage")
    print(json.dumps({"sessions": report["result"]["sessions"], "refusals": len(report["refusals"]),
                      "historicalRosterRejected": True, "nativeAdmissionRequested": False}, sort_keys=True))


if __name__ == "__main__":
    main()
