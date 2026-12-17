from hashlib import sha256
import json
from pathlib import Path
import sys


HERE = Path(__file__).parent
METRICS = ("g", "r", "pairedColor")


def read(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Pin differs: {path.name}")
    return data


def pinned_runner(field, pointers):
    path = HERE.parent / pointers["folder"] / "verifica.py"
    source = read(path, pointers["code"]).decode()
    token = '"transportedBoth": shift}'
    assert source.count(token) == 1
    source = source.replace(token, '"transportedR": {"r": shift["r"]}, "transportedBoth": shift}')
    before = ("    write_json(Path(output), {" if field == "NGC1365" else
              '    engine["write_json"](Path(output), {')
    assert source.count(before) == 1
    start = source.index(before)
    suffix = "})\n\n\nif __name__"
    assert source.count(suffix, start) == 1
    source = source[:start]+source[start:].replace(before, "    return {", 1).replace(suffix, "}\n\n\nif __name__", 1)
    ns = {"__file__": str(path), "__name__": "pinned_dependency"}
    exec(compile(source, str(path), "exec"), ns)
    data = ns["main"]("replay", None)
    baseline = json.loads(read(path.parent / "riscontro.json", pointers["result"]))
    return data, baseline


def assess(field, data, baseline):
    by_variant = {}
    if field == "NGC1365":
        for variant in data["summary"]:
            by_variant[variant] = {day: visit["cases"][variant] for day, visit in data["visits"].items()}
    else:
        by_variant = data["cases"]
    reports = {}
    for variant, days in by_variant.items():
        reports[variant] = per_variant(days)
    assert json.loads(json.dumps(data, allow_nan=False)) == baseline
    return reports


def per_variant(days):
    tested = {}
    methods = ("raw", "historicalG", "transportedG", "transportedBoth")
    for day, group in days.items():
        tested[day] = {}
        for ccd, row in group.items():
            r_only = row.pop("transportedR")
            assert r_only["g"] == row["raw"]["g"] and r_only["r"] == row["transportedBoth"]["r"]
            tested[day][ccd] = {"rOnlyRms": r_only, "deltas": {
                method: {band: r_only[band]-row[method][band] for band in METRICS}
                for method in methods}}
    all_cells = [cell for sample in tested.values() for cell in sample.values()]
    assert len(all_cells) == 12
    summary = {}
    for method in methods:
        diffs = [cell["deltas"][method] for cell in all_cells]
        summary[method] = {
            "strictImprovement": {band: sum(cell[band] < 0 for cell in diffs) for band in METRICS},
            "exactEquality": {band: sum(cell[band] == 0 for cell in diffs) for band in METRICS},
            "rAndColorStrictGNotWorse": sum(cell["r"] < 0 and cell["pairedColor"] < 0 and cell["g"] <= 0
                                           for cell in diffs),
            "rmsDeltaRangeMag": {band: [min(cell[band] for cell in diffs), max(cell[band] for cell in diffs)]
                                 for band in METRICS}}
    return {"cases": tested, "summary": summary}


def main(destination):
    protocol = (HERE / "protocollo.json").read_bytes()
    plan = json.loads(protocol)
    results = {}
    for field, pointers in plan["fields"].items():
        data, baseline = pinned_runner(field, pointers)
        results[field] = {"catalogue": pointers["catalog"], "variants": assess(field, data, baseline),
                          "previousReportReproduced": True}
    out = {"schema": "BKL046_DECAM_R_ONLY_DIAGNOSTIC_RESULT_V1", "protocolSha256": sha256(protocol).hexdigest(),
           "fields": results, "postHocMethod": True, "automaticSelectionQualified": False,
           "scientificClosures": 0, "nativeStarted": False}
    with Path(destination).open("x", encoding="utf-8", newline="\n") as file:
        json.dump(out, file, sort_keys=True, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main(sys.argv[1])

