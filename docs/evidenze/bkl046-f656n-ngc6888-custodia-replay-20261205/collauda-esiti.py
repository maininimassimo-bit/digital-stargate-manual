from io import BytesIO
from pathlib import Path
import copy
import importlib.util
import json
import sys
import tarfile
import tempfile


directory = Path(sys.argv[1])
spec = importlib.util.spec_from_file_location("reader", directory / "leggi-esito.py")
reader = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reader)


def bundle(path, rows):
    with tarfile.open(path, "w", format=tarfile.USTAR_FORMAT) as out:
        for name, value in rows.items():
            raw = value if isinstance(value, bytes) else json.dumps(value).encode("ascii")
            member = tarfile.TarInfo(name)
            member.size = len(raw)
            out.addfile(member, BytesIO(raw))


def records():
    rows = {
        "result/exit.txt": b"0\n",
        "result/run.log": b"fixture\n",
        "result/runtime.json": [{"name": package, "version": release}
                                for package, release in reader.replay.EXPECTED_VERSIONS.items()],
    }
    inputs = reader.replay.read_inputs()["archiveInputs"]
    for run, (visit, stage) in reader.RUNS.items():
        spec = inputs[visit]
        files = {}
        for exposure, stages in spec.items():
            files[f"{exposure}_{stage}.fits"] = {
                "inputSha256": stages[stage]["sha256"], "outputSha256": "2" * 64,
                "chips": {chip: {"pixels": reader.PIXELS, "both": 2, "archivedOnly": 1,
                                 "regeneratedOnly": 0, "otherBitsChanged": 0,
                                 "bit4096Exact": False} for chip in ("1", "2")},
            }
        prefix = f"result/{run}"
        rows[prefix + "/replay-exit.txt"] = b"0\n"
        rows[prefix + "/replay.log"] = b"fixture\n"
        rows[prefix + "/esito-replay.json"] = {
            "files": files, "visit": visit, "stage": stage, "inputHashReceipt": reader.replay.RECEIPT_SHA,
            "executed": True, "inputsVerified": len(spec), "scientificClosure": False, "logSha256": "3" * 64,
        }
    return rows


def exercise(root, scenario, rows, expected_error=None):
    disk, output = root / (scenario + ".raw"), root / scenario
    bundle(disk, rows)
    try:
        index = reader.read_bundle(disk, output)
        result = reader.verify_runs(output, index)
    except ValueError as exc:
        if expected_error is None or not str(exc).startswith(expected_error):
            raise
        return scenario
    assert expected_error is None
    if scenario == "success":
        assert result["nativeExecutionVerified"] and len(result["runs"]) == 4
        assert sum(row["chips"] for row in result["runs"].values()) == 20
    else:
        assert result["guestExit"] == 10 and not result["nativeExecutionVerified"]
    return scenario


with tempfile.TemporaryDirectory(prefix="dsg-ngc6888-result-") as scratch:
    root = Path(scratch)
    original = records()
    finished = [exercise(root, "success", original)]
    altered = copy.deepcopy(original)
    runs = altered["result/ifiv01040-flt/esito-replay.json"]["files"]
    next(iter(runs.values()))["chips"]["1"]["archivedOnly"] = reader.PIXELS
    finished.append(exercise(root, "wrong_counts", altered, "Inconsistent DQ comparison"))
    incomplete = {name: value for name, value in original.items() if not name.startswith("result/ifiv02020-flc/")}
    finished.append(exercise(root, "incomplete_success", incomplete, "Guest returned zero"))
    incomplete["result/exit.txt"] = b"10\n"
    finished.append(exercise(root, "partial_failure", incomplete))
    traversal = dict(original)
    traversal["result/../oops.txt"] = b"outside"
    finished.append(exercise(root, "traversal", traversal, "Unexpected result entry"))
    wrong = copy.deepcopy(original)
    wrong["result/runtime.json"][0]["version"] = "0.0.0"
    finished.append(exercise(root, "runtime_mismatch", wrong, "Unexpected guest versions"))

with Path(sys.argv[2]).open("x", encoding="utf-8", newline="\n") as out:
    print(json.dumps({"synthetic": True, "casesPassed": finished,
                      "readerSha256": reader.checksum(directory / "leggi-esito.py")}, indent=2, sort_keys=True), file=out)
