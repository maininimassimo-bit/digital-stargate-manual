import ast
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import random
import re
import shutil
import sys
import tempfile
import xml.etree.ElementTree as ET


PINS = {
    "dark_batch_storage.py": "ac7f49d6f60df0db486b0dde038efb0519685d608d1bfc0773ccb85a64cf312a",
    "native_dark_staging.py": "2064018d72f819fddfd3a9fae367d3e2d498d540bff16659dded9d260e3859c2",
    "native_dark_supervisor.py": "8247747dd148c4d16fe45cab07508200db2d0bbe52014ffae19e43d445964452",
    "native_linear_supervisor.py": "4ef0994b9e5dee34213e515b297f2da15ae304689a15980276d45229e19e3115",
}


def hash_file(path):
    with path.open("rb") as file:
        return file_digest(file, "sha256").hexdigest()


def read_source(directory, name):
    raw = (directory / name).read_bytes()
    if sha256(raw).hexdigest() != PINS[name]:
        raise ValueError(f"Pin differs: {name}")
    return raw.decode("utf-8").replace("\r\n", "\n")


def disk(root):
    usage = shutil.disk_usage(root)
    return dict(totalBytes=usage.total, freeBytes=usage.free)


def main(candidate, previous, settings, scratch, out):
    if os.environ.get("COMPUTERNAME", "").upper() != "DSG-SHARED" or scratch.drive.upper() != "O:":
        raise ValueError("Rehearsal must use O: in DSG-Shared")
    code = candidate / "package/tools/scientific_transients"
    sources = {name: read_source(code, name) for name in PINS}
    if "storage['requiredFreeBytes'],'DARK_STAGING_FREE_SPACE'" not in sources["native_dark_staging.py"]:
        raise ValueError("PREPARE capacity check differs")
    if "shutil.disk_usage(work).free>=c['requiredFreeBytes'],'DARK_SUPERVISOR_FREE_SPACE'" not in sources["native_dark_supervisor.py"]:
        raise ValueError("START capacity check differs")
    launcher = sources["native_linear_supervisor.py"]
    if "cwd=work" not in launcher or "stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL" not in launcher:
        raise ValueError("Native process path or transport differs")
    raw_before = settings.read_bytes()
    root = ET.fromstring(raw_before)
    swaps = [Path(row.text) for row in root.iter() if re.fullmatch(r"SwapDirectory\d+", row.get("k", ""))
             and row.text and row.text.strip()]
    if not swaps or any(not p.is_dir() for p in swaps):
        raise ValueError("Configured swap path unavailable")

    expr = ast.parse(sources["dark_batch_storage.py"])
    names = {"MIB", "PRODUCT_CAP"}
    nodes = [node for node in expr.body if
             (isinstance(node, ast.Assign) and node.targets[0].id in names)
             or (isinstance(node, ast.FunctionDef) and node.name == "_estimate")]
    env = {}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), "<pinned-storage-estimate>", "exec"), env)
    base = env["_estimate"](2, 2 * 5 + 6, 2752, 2160)
    # Pair allowance from calibration_storage_estimate in the pinned source.
    slots = 5 // 2 + 5 % 2 + 3
    extra_per_copy = slots * (800 + 768 + 4 + 8) * 1024
    estimate = base["requiredFreeBytes"] + 2 * extra_per_copy + 16 * 1024 ** 2
    verified = json.loads(previous.read_bytes())
    if estimate != verified["requiredFreeBytes"] or base["nativeScratchAndUnboundedLogsCovered"]:
        raise ValueError("Exact signed PREPARE sizing did not replay")

    snapshot = {name: disk(Path(name + ":/")) for name in ("C", "O", "K")}
    if snapshot["O"]["freeBytes"] < estimate:
        raise ValueError("O: below verified native admission floor")
    try:
        snapshot["permanentShare"] = disk(Path(r"\\172.30.246.1\DSG-K-BKL051-Permanent$"))
    except OSError as exc:
        snapshot["permanentShare"] = {"queryError": exc.winerror}
    swap_report = [dict(volume=p.drive, **disk(p)) for p in swaps]

    per_map = base["rawFloat64MapBytes"] // 2
    rng = random.Random(5106)
    maps = []
    with tempfile.TemporaryDirectory(prefix="f06-capacity-", dir=scratch) as name:
        work = Path(name)
        for label in ("map-a.bin", "map-b.bin"):
            source = work / label
            dest = work / ("retained-" + label)
            with source.open("xb") as f:
                remaining = per_map
                while remaining:
                    count = min(1024 ** 2, remaining)
                    f.write(rng.randbytes(count))
                    remaining -= count
                f.flush()
                os.fsync(f.fileno())
            with source.open("rb") as f, dest.open("xb") as g:
                shutil.copyfileobj(f, g, length=1024 ** 2)
                g.flush()
                os.fsync(g.fileno())
            pin = hash_file(source)
            if hash_file(dest) != pin or source.stat().st_size != per_map or dest.stat().st_size != per_map:
                raise ValueError("Synthetic copy differs")
            maps.append(dict(bytes=per_map, sha256=pin))
        during = disk(scratch)["freeBytes"]

    if settings.read_bytes() != raw_before:
        raise ValueError("Swap configuration changed during readback")
    receipt = dict(schema="BKL051_F06_OUTPUT_AND_SWAP_CAPACITY_V1", snapshot=snapshot,
                   configuredSwap=swap_report, sourcePins=PINS, admissionEstimateBytes=estimate,
                   headroomBytes=snapshot["O"]["freeBytes"]-estimate, model=base,
                   pairProtocolAllowancePerCopy=extra_per_copy, maps=maps, bytesWritten=4*per_map,
                   outputFreeDuring=during, outputFreeAfter=disk(scratch)["freeBytes"],
                   nativeScratchAndUnboundedLogsCovered=False,
                   admissionRequested=False, pixInsightStarted=False)
    with out.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(receipt, f, indent=2, sort_keys=True)
        f.write("\n")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
