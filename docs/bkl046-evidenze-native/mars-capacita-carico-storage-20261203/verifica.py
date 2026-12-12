from datetime import datetime, timezone
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import shutil
import stat
import sys
import tempfile
import time


GIB = 1024 ** 3
MIB = 1024 ** 2
CHUNK = 4 * MIB
FREE_FLOOR = 256 * MIB
STAGE = Path(r"O:\BKL046-MARS-custodia-v12\staging\BKL046-Stream34-candidata-local-v11")
INPUTS = [
    ("native_stream_host_memory_preflight_h_v1.py", "952317ec8482193104dd566fb4417e0ab5d574d4e63dc8803f5f04fbd332a1d1"),
    ("weighted_native_memory_budget_h_v1.py", "ae3eb2c069a0fe383d8e1c0226de969ff05999247cbe32c9b1d2d74b397910df"),
]
FILES = {
    "input-n1.fits": 33_517_440,
    "input-n2.fits": 33_517_440,
    **{f"field-{field}-{kind}.xisf": 80 * MIB for field in (1, 2) for kind in ("calibration", "model")},
    **{f"field-{field}.console": MIB for field in (1, 2)},
    **{f"field-{field}.json": 32 * 1024 for field in (1, 2)},
    "temporary-1.bin": 64 * MIB,
    "temporary-2.bin": 64 * MIB,
}


def verify_file(path, expected):
    with path.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError(f"Unexpected digest for {path.name}")


def main():
    report = Path(sys.argv[1]).resolve(strict=False)
    if os.name != "nt" or os.environ.get("COMPUTERNAME", "").upper() != "DSG-SHARED":
        raise RuntimeError("Run on DSG-Shared")
    if report.exists():
        raise FileExistsError(report)
    for name, sha in INPUTS:
        verify_file(STAGE / name, sha)
    sys.path.insert(0, str(STAGE))
    from native_stream_host_memory_preflight_h_v1 import MemoryReserveUnavailable, require_host_reserves

    def snapshot(label):
        try:
            counters = require_host_reserves("OPERATOR_BEFORE_CUSTODIAN")
            passed = True
        except MemoryReserveUnavailable as exc:
            counters = exc.snapshot
            passed = False
        return dict(label=label, ramAvailableBytes=counters["availablePhysicalBytes"],
                    commitAvailableBytes=counters["availableCommitBytes"], reservesPassed=passed,
                    reasons=counters["budgetReasons"],
                    freeBytes={drive:shutil.disk_usage(drive + ":/").free for drive in ("C", "K", "O")})

    before = snapshot("before")
    total = sum(FILES.values())
    if not before["reservesPassed"]:
        raise RuntimeError("Insufficient memory reserves before writing")
    if before["freeBytes"]["O"] < total + FREE_FLOOR:
        raise RuntimeError("Space insufficient for fixture and retained free floor")

    volume = Path("O:/")
    folder = Path(tempfile.mkdtemp(prefix="BKL046-storage-fixture-",dir=volume))
    written = []
    owned = []
    samples = [before]
    started = time.monotonic()
    try:
        if folder.parent != volume or not folder.name.startswith("BKL046-storage-fixture-"):
            raise ValueError("Unexpected test folder")
        if folder.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("Unexpected reparse point")
        for name, size in FILES.items():
            dest = folder / (name + ".partial")
            digest = sha256()
            with dest.open("xb") as stream:
                owned.append(dest)
                left = size
                while left:
                    amount = min(CHUNK, left)
                    if shutil.disk_usage(volume).free < FREE_FLOOR + amount:
                        raise RuntimeError("Space floor reached during fixture")
                    block = os.urandom(amount)
                    if stream.write(block) != amount:
                        raise OSError("Short fixture write")
                    digest.update(block)
                    left -= amount
                stream.flush()
                os.fsync(stream.fileno())
            target = folder / name
            dest.rename(target)
            owned[-1] = target
            written.append((target, size, digest.hexdigest()))
            samples.append(snapshot(name))
        peak = snapshot("all_files_present")
        samples.append(peak)
        for file, size, digest in written:
            if file.stat().st_size != size:
                raise ValueError(f"Wrong size {file.name}")
            verify_file(file, digest)
    finally:
        for file in reversed(owned):
            file.unlink()
        folder.rmdir()
    after = snapshot("after_cleanup")
    samples.append(after)
    data = dict(schema="BKL046_MARS_STORAGE_CAPACITY_PAYLOAD_FIXTURE_V1",
                utc=datetime.now(timezone.utc).isoformat(), host="DSG-SHARED",
                nativeWorkVolume="O", registryVolume="K", retainedSpaceFloorBytes=FREE_FLOOR,
                payloadFootprintBytes=total, estimatedInputOutputBytes=total-128*MIB, additiveScratchFixtureBytes=128*MIB,
                files=[dict(name=file.name,bytes=size,sha256=digest) for file,size,digest in written],
                measures=samples, scratchRemoved=not folder.exists(),
                minimumAvailablePhysicalBytes=min(row["ramAvailableBytes"] for row in samples),
                minimumAvailableCommitBytes=min(row["commitAvailableBytes"] for row in samples),
                minimumVolumeOFreeBytes=min(row["freeBytes"]["O"] for row in samples),
                elapsedSeconds=round(time.monotonic()-started,3),
                memoryObservationScope="Samples during payload writes; fixture did not simulate PixInsight memory load",
                canonicalRegistryWritten=False, admissionRequested=False, pixInsightStarted=False)
    with report.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(data,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()

