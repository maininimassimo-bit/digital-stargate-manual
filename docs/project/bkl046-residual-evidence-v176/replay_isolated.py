"""Replay the installed R4 process custody against a disposable registry."""

from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import shutil
import subprocess
import sys

from binding import OPERATIONS

ROOT = Path(r"K:\DigitalStarGate\pixinsight-coordination-20261114-r1")
HERE = Path(__file__).resolve().parent
ADAPTER_PIN = "2fe08ef35c126f97b9fce3e382070acf21070ebe8c76fcf5519dc393024464a2"
GUARD_PIN = "d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335"
ENTRY = b"const ENTRY='K:/DigitalStarGate/pixinsight-coordination-20261114-r1/coordinator.py';"


def digest(raw):
    return sha256(raw).hexdigest()


def capture(folder):
    return {item.name: digest(item.read_bytes()) for item in folder.iterdir() if item.is_file()}


def main():
    node = shutil.which("node.exe")
    assert node
    adapter = (ROOT / "original-parent-adapter.cjs").read_bytes()
    coordinator = (ROOT / "coordinator.py").read_bytes()
    assert digest(adapter) == ADAPTER_PIN and digest(coordinator) == GUARD_PIN
    assert adapter.count(ENTRY) == 1

    rows = []
    for bank, operation in OPERATIONS.items():
        for scenario in ("success", "wrong-operation", "wrong-pin", "wrong-descriptor"):
            with TemporaryDirectory(dir=HERE, prefix="isolated-guardian-") as temporary:
                work = Path(temporary)
                state = work / "state"
                state.mkdir()
                local = work / "coordinator.py"
                local.write_bytes(coordinator)
                entry = work / "isolated_entry.py"
                entry.write_text(
                    "import runpy\n"
                    f"code = runpy.run_path({str(local)!r})\n"
                    f"state = code['Path']({str(state)!r})\n"
                    f"raise SystemExit(code['serve']('BKL-046', {operation!r}, state, code['scan_pixinsight']))\n",
                    encoding="utf-8",
                )
                adapter_source = "const ENTRY=" + json.dumps(str(entry)) + ";"
                (work / "adapter.cjs").write_bytes(adapter.replace(ENTRY, adapter_source.encode()))
                result = subprocess.run([node, str(HERE / "replay.cjs"), sys.executable,
                                         str(work), bank, operation, scenario],
                                        capture_output=True, timeout=45)
                if result.returncode:
                    raise RuntimeError(f"{bank} {scenario}: {result.stderr.decode(errors='replace')}")
                rows.append(json.loads(result.stdout))

    report = dict(schema="BKL046_DRIZZLE_R4_FD3_PARENT_ISOLATED_V1", cases=rows,
                  coordinatorSha256=GUARD_PIN, adapterOriginalSha256=ADAPTER_PIN,
                  isolatedAdapterChange="entry path only",
                  usedLiveWindowsProcessInventory=True, canonicalRegistryAccessed=False,
                  nativeAdmissionRequested=False, pixInsightStarted=False, scientificClosures=0)
    with (Path(sys.argv[1])).open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, indent=2)
        stream.write("\n")
    print(json.dumps(report))


if __name__ == "__main__":
    main()