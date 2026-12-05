"""Measure whether both tested SN 1987A pairs add distinct sources in each group."""
from hashlib import file_digest, sha256
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).parent
ROOT = HERE.parent
METHOD = ROOT / "BKL046-F656N-NGC6440-intervalli-profilo-v710" / "verifica.py"
METHOD_PIN = "2af43348cecc078b1badbf2161b20a1f8826ae0a8699802b48672c22fd286206"
CASES = (
    ("BKL046-F656N-SN1987A-parallelo-registrazione-20261205",
     "6d603810865198577d7519e24d02155262c77217894eaa44b98f233b6f983d61"),
    ("BKL046-F656N-SN1987A-parallelo-seconda-coppia-20261205",
     "86d1426f51a8247d562de489ddf2e9c15fd6fb642978633f74f223a06616da45"),
)
EXPECTED = {
    1: ([17, 3, 14], [18, 10, 16]),
    2: ([15, 14, 14], [15, 11, 17]),
}


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def group_sets(folder, script_pin, chip, runtime, expected):
    folder = ROOT / folder
    script = folder / "verifica-fotometria.py"
    if digest(script) != script_pin:
        raise ValueError(f"Photometry pin differs: {script}")
    report_path = folder / f"fotometria-UVIS{chip}-a.json"
    baseline_sha = digest(report_path)
    observed = []

    def trace_method(frame, event, arg):
        loc = frame.f_locals
        if event == "line" and "result" in loc and "sourcesBeforeProfileByBlock" in loc["result"]:
            a, b = loc["a"], loc["b"]
            groups = tuple(set() for _ in range(3))
            for sid in a.keys() & b.keys():
                if all("stamp" in cat[sid][3] for cat in (a, b)):
                    groups[loc["p"]["split"](b[sid][3]["xy"])].add(str(sid))
            observed.append(groups)
            frame.f_trace_lines = False
        return trace_method

    def trace_entry(frame, event, arg):
        if event == "call" and frame.f_code.co_name == "main" and Path(frame.f_code.co_filename) == METHOD:
            return trace_method
        return None

    argv, path = sys.argv[:], sys.path[:]
    try:
        sys.argv = [str(script), str(chip), runtime, str(report_path)]
        sys.settrace(trace_entry)
        runpy.run_path(str(script), run_name="__main__")
    finally:
        sys.settrace(None)
        sys.argv = argv
        sys.path[:] = path
    if len(observed) != 1 or [len(group) for group in observed[0]] != expected:
        raise ValueError(f"Photometric groups differ: {folder.name}")
    if digest(report_path) != baseline_sha:
        raise ValueError("Archived result changed")
    return observed[0], baseline_sha


def main():
    chip, runtime, output = sys.argv[1:]
    chip = int(chip)
    if digest(METHOD) != METHOD_PIN:
        raise ValueError("Frozen method differs")
    captures = [group_sets(folder, pin, chip, runtime, expected)
                for (folder, pin), expected in zip(CASES, EXPECTED[chip], strict=True)]
    left, right = (capture[0] for capture in captures)
    first, second = ({sid: i for i, ids in enumerate(side) for sid in ids} for side in (left, right))
    moved = {sid for sid in first.keys() & second.keys() if first[sid] != second[sid]}
    counts = [len((a | b) - moved) for a, b in zip(left, right, strict=True)]
    source_lists = [sorted((a | b) - moved) for a, b in zip(left, right, strict=True)]
    payload = dict(schema="BKL046_SN1987A_F656N_DISTINCT_REPEAT_SUPPORT_V1",
                   detectorChip=chip, pairReportSha256=[capture[1] for capture in captures],
                   pairCounts=EXPECTED[chip], sharedSourceCount=len(first.keys() & second.keys()),
                   changedGroupCount=len(moved),
                   uniquePerGroup=counts,
                   uniquePerGroupSha256=[sha256("\n".join(ids).encode()).hexdigest() for ids in source_lists],
                   groupThreshold=20, groupsReachingThreshold=sum(n >= 20 for n in counts),
                   pooledPhotometryPerformed=False, independentDatesEstablished=False, scientificClosures=0)
    text = json.dumps(payload, indent=2, sort_keys=True) + "\n"
    with Path(output).open("x", encoding="utf-8", newline="\n") as out:
        out.write(text)
    print(json.dumps(payload), flush=True)


if __name__ == "__main__":
    main()