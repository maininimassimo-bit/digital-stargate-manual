"""Check that the A826 support verifier rejects corrupted evidence."""
import argparse
import copy
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    source = args.directory
    prior = source.parent / "BKL046-30Dor-A826-OH-tre-pose-20261205"
    baseline_path = source / "rollup-08-a.json"
    baseline_bytes = baseline_path.read_bytes()
    baseline = json.loads(baseline_bytes)
    expected_report = (source / "supporto-08-a.json").read_bytes()
    cases = {}
    with tempfile.TemporaryDirectory(prefix="A826-OH-evidence-") as work:
        root = Path(work)
        old, new = root / prior.name, root / source.name
        for archive in (old, new):
            (archive / "ifu").mkdir(parents=True)
        shutil.copyfile(prior / "riscontro.json", old / "riscontro.json")
        for ifu in baseline["ifus"]:
            name = f"IFU-{ifu:02}.json"
            shutil.copyfile(prior / "ifu" / name, old / "ifu" / name)
            shutil.copyfile(source / "ifu" / name, new / "ifu" / name)
        selected = new / "ifu" / "IFU-01.json"
        original = selected.read_bytes()

        def run(name, rollup, error=None):
            data = new / f"{name}-input.json"
            output = new / f"{name}-output.json"
            data.write_text(json.dumps(rollup), encoding="utf-8") if isinstance(rollup, dict) else data.write_bytes(rollup)
            result = subprocess.run(
                [sys.executable, "-I", "-S", "-B", str(source / "scomponi-supporto.py"), str(data), str(output)],
                capture_output=True, check=False,
            )
            if error is None:
                if result.returncode or output.read_bytes() != expected_report:
                    raise RuntimeError(f"{name}: baseline failed")
            elif result.returncode == 0 or output.exists() or error.encode() not in result.stderr:
                raise RuntimeError(f"{name}: expected rejection absent")
            cases[name] = error or "BYTE_IDENTICAL"

        run("baseline", baseline_bytes)
        altered = copy.deepcopy(baseline)
        altered["completeIfuCoverage"] = True
        run("false-completeness", altered, "Unexpected rollup scope")
        altered = copy.deepcopy(baseline)
        altered["byOffsetAngstrom"]["0"]["pose1MinusSky"]["pooledSlices"]["median"] += 1
        run("forged-median", altered, "Four-pose median differs")
        selected.write_bytes(original + b" ")
        run("altered-detector-report", baseline_bytes, "report hash differs")
        detector = json.loads(original)
        metrics = detector["common"]["measurement"]["centreOffsetsA"]["0"]
        metrics["slices"].append(metrics["slices"][0])
        modified = json.dumps(detector).encode()
        selected.write_bytes(modified)
        altered = copy.deepcopy(baseline)
        altered["reportSha256"][selected.name] = sha256(modified).hexdigest()
        run("repinned-duplicate-slice", altered, "duplicate slice or insufficient support")
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump({"baselineSha256": sha256(baseline_bytes).hexdigest(), "cases": cases}, out, sort_keys=True, indent=2)
        out.write("\n")

if __name__ == "__main__":
    main()
