from argparse import ArgumentParser
from hashlib import file_digest
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import sys
import tarfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import replay


RUNS = {f"{visit}-{stage}": (visit, stage)
        for visit in ("ifiv01040", "ifiv02020") for stage in ("flt", "flc")}
ROOT_FILES = {"exit.txt", "run.log", "runtime.json"}
RUN_FILES = {"esito-replay.json", "replay.log", "replay-exit.txt"}
HASH = re.compile(r"[0-9a-f]{64}")
PIXELS = 2051 * 4096


def allowed(member):
    parts = PurePosixPath(member.name).parts
    if not parts or parts[0] != "result":
        return False
    if member.isdir():
        return len(parts) == 1 or (len(parts) == 2 and parts[1] in RUNS)
    if not member.isfile() or not 0 < member.size <= 16 * 1024 * 1024:
        return False
    return ((len(parts) == 2 and parts[1] in ROOT_FILES)
            or (len(parts) == 3 and parts[1] in RUNS and parts[2] in RUN_FILES))


def checksum(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def read_bundle(disk, destination):
    destination.mkdir()
    manifest = {}
    seen = set()
    with tarfile.open(disk, "r:") as bundle:
        for member in bundle:
            name = member.name
            if name.casefold() in seen or not allowed(member):
                raise ValueError(f"Unexpected result entry: {name}")
            seen.add(name.casefold())
            path = destination.joinpath(*PurePosixPath(name).parts)
            if member.isdir():
                path.mkdir(exist_ok=True, parents=True)
            else:
                path.parent.mkdir(exist_ok=True, parents=True)
                with bundle.extractfile(member) as src, path.open("xb") as dst:
                    shutil.copyfileobj(src, dst)
                if path.stat().st_size != member.size:
                    raise ValueError(f"Unexpected length: {name}")
                manifest[name] = {"size": member.size, "sha256": checksum(path)}
    return manifest


def verify_runs(output, manifest):
    input_plan = replay.read_inputs()["archiveInputs"]
    base = output / "result"
    guest_exit = int((base / "exit.txt").read_text())
    observed = {}
    for run, (visit, stage) in RUNS.items():
        folder = base / run
        exit_file = folder / "replay-exit.txt"
        if not exit_file.is_file():
            observed[run] = {"exit": None}
            continue
        exit_code = int(exit_file.read_text())
        observed[run] = {"exit": exit_code}
        if exit_code:
            continue
        record = json.loads((folder / "esito-replay.json").read_bytes())
        expected = {f"{exposure}_{stage}.fits": stages[stage]["sha256"]
                    for exposure, stages in input_plan[visit].items()}
        if (record["visit"], record["stage"], record["inputHashReceipt"], record["executed"],
            record["inputsVerified"], record["scientificClosure"]) != (
            visit, stage, replay.RECEIPT_SHA, True, len(expected), False):
            raise ValueError(f"Wrong run identity: {run}")
        if set(record["files"]) != set(expected) or not HASH.fullmatch(record["logSha256"]):
            raise ValueError(f"Wrong products: {run}")
        totals = dict.fromkeys(("pixels", "both", "archivedOnly", "regeneratedOnly", "otherBitsChanged"), 0)
        exact_chips = 0
        for name, result in record["files"].items():
            if (result["inputSha256"] != expected[name] or not HASH.fullmatch(result["outputSha256"])
                or set(result["chips"]) != {"1", "2"}):
                raise ValueError(f"Wrong file identity: {name}")
            for chip in result["chips"].values():
                if any(type(chip[key]) is not int or not 0 <= chip[key] <= PIXELS for key in totals):
                    raise ValueError(f"Impossible count: {name}")
                exact = chip["archivedOnly"] == chip["regeneratedOnly"] == 0
                union = chip["both"] + chip["archivedOnly"] + chip["regeneratedOnly"]
                if chip["pixels"] != PIXELS or union > PIXELS or chip["bit4096Exact"] is not exact:
                    raise ValueError(f"Inconsistent DQ comparison: {name}")
                exact_chips += int(exact)
                for key in totals:
                    totals[key] += chip[key]
        observed[run].update(totals, exactBit4096Chips=exact_chips, chips=2 * len(expected))
    if guest_exit == 0 and not all(entry["exit"] == 0 for entry in observed.values()):
        raise ValueError("Guest returned zero without four complete runs")
    versions = {}
    if (base / "runtime.json").is_file():
        packages = json.loads((base / "runtime.json").read_bytes())
        seen = {package["name"].lower(): package["version"] for package in packages}
        versions = {package: seen[package] for package in replay.EXPECTED_VERSIONS}
        if versions != replay.EXPECTED_VERSIONS:
            raise ValueError("Unexpected guest versions")
    elif guest_exit == 0:
        raise ValueError("Missing runtime receipt")
    return {"guestExit": guest_exit, "runs": observed, "runtime": versions, "files": manifest,
            "nativeExecutionVerified": guest_exit == 0, "scientificClosure": False}


def main():
    parser = ArgumentParser()
    parser.add_argument("disk", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    manifest = read_bundle(args.disk, args.destination)
    summary = verify_runs(args.destination, manifest)
    with (args.destination / "esito-guest.json").open("x", encoding="utf-8", newline="\n") as out:
        print(json.dumps(summary, indent=2, sort_keys=True), file=out)
    print(json.dumps({key: summary[key] for key in ("guestExit", "runs")}, sort_keys=True))
    raise SystemExit(0 if summary["nativeExecutionVerified"] else 1)


if __name__ == "__main__":
    main()
