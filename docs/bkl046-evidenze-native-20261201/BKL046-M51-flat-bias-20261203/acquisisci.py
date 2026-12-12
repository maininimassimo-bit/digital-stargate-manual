import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from zlib import crc32


ORIGIN = "BKL046-CFA-Whirlpool-EOS6D-v1"
READER_PIN = "23f40b5f9f5a188368f59c95c50891a6d1019494cdc3bc3ed810cbb9abcc2140"
MEMBERS = {
    "flat-1.CR2": "WhirlpoolGalaxy/flats/IMG_1699.CR2",
    "flat-2.CR2": "WhirlpoolGalaxy/flats/IMG_1700.CR2",
    "flat-3.CR2": "WhirlpoolGalaxy/flats/IMG_1701.CR2",
    "bias-1.CR2": "WhirlpoolGalaxy/biases/IMG_1693.CR2",
    "bias-2.CR2": "WhirlpoolGalaxy/biases/IMG_1694.CR2",
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sources", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    directory = args.sources / ORIGIN
    reader = (directory / "acquisisci.py").read_bytes()
    if sha256(reader).hexdigest() != READER_PIN:
        raise ValueError("Frozen ZIP64 range reader differs")
    prefix, marker, _ = reader.decode("utf-8-sig").partition("tail = args.tail.read_bytes()")
    if not marker:
        raise ValueError("Frozen network entry boundary differs")
    scope = {"__name__": "frozen_range_reader"}
    saved = sys.argv
    try:
        sys.argv = ["acquisisci.py", "unused", "unused"]
        exec(compile(prefix, str(directory / "acquisisci.py"), "exec"), scope)
    finally:
        sys.argv = saved
    tail = (directory / "coda.bin").read_bytes()
    if sha256(tail).hexdigest() != scope["TAIL_PIN"]:
        raise ValueError("Frozen ZIP64 tail differs")
    args.output.mkdir(parents=True, exist_ok=True)
    if any(entry.name not in MEMBERS or not entry.is_file() for entry in args.output.iterdir()):
        raise ValueError("Unexpected acquisition directory contents")
    samples = []
    with TemporaryDirectory(prefix="flat-bias-ranges-", dir=args.output) as work:
        source = scope["RangeReader"](Path(work), tail)
        with ZipFile(source) as archive:
            if len(archive.namelist()) != len(set(archive.namelist())):
                raise ValueError("Duplicate archive members")
            for name, member in MEMBERS.items():
                entry = archive.getinfo(member)
                target = args.output / name
                if not 0 < entry.file_size <= 40_000_000 or not 0 < entry.compress_size <= 40_000_000:
                    raise ValueError("Unexpected member size")
                if target.exists() and target.stat().st_size != entry.file_size:
                    raise ValueError("Existing acquisition has an unexpected length")
                raw = target.read_bytes() if target.exists() else archive.read(entry)
                if len(raw) != entry.file_size or crc32(raw) != entry.CRC:
                    raise ValueError("ZIP member length or CRC mismatch")
                if not target.exists():
                    with target.open("xb") as out:
                        out.write(raw)
                samples.append({"name": name, "member": member, "bytes": len(raw), "crc32": f"{entry.CRC:08x}",
                                "sha256": sha256(raw).hexdigest()})
                print(f"Verified {name}", flush=True)
        acquired = {
            "schema": "BKL046_M51_FLAT_BIAS_RAW_ACQUISITION_V1",
            "url": scope["URL"],
            "sourceBytes": scope["SIZE"],
            "etag": scope["ETAG"],
            "tailSha256": scope["TAIL_PIN"],
            "rangeReaderSha256": READER_PIN,
            "rangesThisRun": source.ranges,
            "samples": samples,
        }
    with (args.output / "acquisizione.json").open("x", encoding="utf-8", newline="\n") as out:
        json.dump(acquired, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
