import argparse
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from zlib import crc32


ORIGIN = {
    "URL": "https://amor.cms.hu-berlin.de/~rodrigus/Resources/LeoTriplett.zip",
    "SIZE": 3383316407,
    "ETAG": '"c9a94fb7-5df0ef0baeb0b"',
    "TAIL_PIN": "1a218ed5b2721cca90aa0d93cc9b004c773bdedf788d9ea0b116418440af1bea",
    "BUDGET": 85_000_000,
}
READER_PIN = "23f40b5f9f5a188368f59c95c50891a6d1019494cdc3bc3ed810cbb9abcc2140"


def main():
    parser = argparse.ArgumentParser()
    for key in ("sources", "tail", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    path = args.sources / "BKL046-CFA-Whirlpool-EOS6D-v1/acquisisci.py"
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != READER_PIN:
        raise ValueError("Frozen ZIP64 range reader differs")
    prefix, barrier, _ = raw.decode("utf-8-sig").partition("tail = args.tail.read_bytes()")
    if not barrier:
        raise ValueError("Frozen reader entry boundary differs")
    scope = {"__name__": "frozen_range_reader"}
    saved = sys.argv
    try:
        sys.argv = ["acquisisci.py", "unused", "unused"]
        exec(compile(prefix, str(path), "exec"), scope)
    finally:
        sys.argv = saved
    scope.update(ORIGIN)
    tail = args.tail.read_bytes()
    if len(tail) != 65536 or sha256(tail).hexdigest() != ORIGIN["TAIL_PIN"]:
        raise ValueError("Frozen Leo ZIP64 tail differs")
    args.output.mkdir(parents=True, exist_ok=True)
    names = [f"sample-{index}.CR2" for index in (1, 2, 3)]
    if any(entry.name not in names or not entry.is_file() for entry in args.output.iterdir()):
        raise ValueError("Unexpected acquisition contents")

    with TemporaryDirectory(prefix="leo-zip-ranges-", dir=args.output) as work:
        source = scope["RangeReader"](Path(work), tail)
        with ZipFile(source) as archive:
            if len(archive.namelist()) != len(set(archive.namelist())):
                raise ValueError("Duplicate archive members")
            choices = sorted(entry.filename for entry in archive.infolist()
                             if entry.filename.lower().endswith(".cr2")
                             and any(part.lower() == "lights" for part in PurePosixPath(entry.filename).parts[:-1]))
            if len(choices) < 3:
                raise ValueError("Insufficient scientific captures")
            selected = [choices[i] for i in (0, len(choices)//2, -1)]
            images = []
            for name, member in zip(names, selected, strict=True):
                entry = archive.getinfo(member)
                if not 0 < entry.file_size <= 40_000_000 or not 0 < entry.compress_size <= 40_000_000:
                    raise ValueError("Unexpected CR2 size")
                output = args.output / name
                if output.exists() and output.stat().st_size != entry.file_size:
                    raise ValueError("Existing acquisition has an unexpected length")
                frame = output.read_bytes() if output.exists() else archive.read(entry)
                if len(frame) != entry.file_size or crc32(frame) != entry.CRC:
                    raise ValueError("ZIP64 member checksum mismatch")
                if not output.exists():
                    with output.open("xb") as target:
                        target.write(frame)
                images.append({"file": name, "member": member, "bytes": len(frame),
                               "sha256": sha256(frame).hexdigest(), "crc32": f"{entry.CRC:08x}"})
                print(f"Verified {name}", flush=True)
        result = {"schema": "BKL046_LEO_INDEPENDENT_RAW_ACQUISITION_V1", "origin": ORIGIN,
                  "readerSha256": READER_PIN, "scientificLightCount": len(choices),
                  "selected": "first, middle and last in lexicographic order", "samples": images,
                  "rangesThisRun": source.ranges}
    with (args.output / "acquisizione.json").open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
