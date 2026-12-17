"""Inventory the three published EOS 6D central directories using saved ZIP tails."""
from collections import Counter
from hashlib import sha256
from pathlib import Path, PurePosixPath
import json
import sys
from zipfile import ZipFile

base, output = map(Path, sys.argv[1:])
root = Path(__file__).parent
m51 = base / "BKL046-CFA-Whirlpool-EOS6D-v1"
leo = base / "BKL046-Leo-RAW-indipendente-20261203"
config = {
    "M51": (m51/"coda.bin", 4422280670, "6ff2cc1be5f742a4fd020ea99413a8d7ec39928041079f7d8147c508e6a78057"),
    "Leo": (leo/"coda.bin", 3383316407, "1a218ed5b2721cca90aa0d93cc9b004c773bdedf788d9ea0b116418440af1bea"),
    "M31": (root/"andromeda-tail.bin", 803306833, "b236fde70743278dc b266c62d15f0ad1b92b34178d9802cd3c55c55bd9dbab08".replace(" ", "")),
}


class Tail:
    def __init__(self, data, size):
        self.data = data
        self.size = size
        self.offset = 0

    def seek(self, offset, whence=0):
        self.offset = [0, self.offset, self.size][whence] + offset
        if not 0 <= self.offset <= self.size:
            raise OSError("Seek outside origin")
        return self.offset

    def tell(self):
        return self.offset

    def read(self, length=-1):
        start = self.offset
        if start < self.size - len(self.data):
            raise OSError("Central directory is outside acquired byte range")
        last = self.size if length < 0 else min(start+length, self.size)
        self.offset = last
        origin = self.size-len(self.data)
        return self.data[start-origin:last-origin]


def inspect(tail, bytes_origin):
    with ZipFile(Tail(tail, bytes_origin)) as archive:
        entries = [info for info in archive.infolist() if not info.is_dir()]
    if len({item.filename for item in entries}) != len(entries):
        raise ValueError("Duplicate archive members")
    extensions = Counter(PurePosixPath(entry.filename).suffix.casefold() for entry in entries)
    lights = [entry for entry in entries if any(
        p.casefold().startswith("light") for p in PurePosixPath(entry.filename).parts[:-1])]
    counts = Counter(PurePosixPath(entry.filename).suffix.casefold() for entry in lights)
    dates = {}
    for entry in lights:
        suffix = PurePosixPath(entry.filename).suffix.casefold()
        stamp = "-".join((str(entry.date_time[0]), f"{entry.date_time[1]:02d}", f"{entry.date_time[2]:02d}"))
        dates.setdefault(suffix, Counter())[stamp] += 1
    return dict(memberCount=len(entries), memberExtensions=extensions, lightExtensions=counts,
                zipMemberDatesByLightExtension=dates)


report = {}
for field, (path, origin_bytes, wanted) in config.items():
    data = path.read_bytes()
    if len(data) != 65536 or sha256(data).hexdigest() != wanted:
        raise ValueError(f"{field} tail differs")
    report[field] = dict(tailSha256=wanted, originBytes=origin_bytes, **inspect(data, origin_bytes))
result = dict(schema="BKL046_EOS6D_PUBLISHED_ARCHIVE_NIGHT_INVENTORY_V1",
              fields=report, memberDatesAreExposureTimes=False, rawExposureBytesRead=0,
              nativeExecutions=0, scientificClosures=0)
with output.open("x", encoding="utf-8", newline="\n") as out:
    json.dump(result, out, sort_keys=True, indent=2, allow_nan=False)
    out.write("\n")