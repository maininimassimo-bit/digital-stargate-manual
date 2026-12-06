"""Locate unresolved BLU06 byte objects in four pinned sibling native archives."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
from zipfile import ZipFile

PINS = {
    "bkl051-flat02-native-20261114-r1.zip": ("f654273c1894cc73e918047b13b1a481717e13576cfdcad4c2468d4cec5f6d22", 969),
    "bkl051-flat03-native-20261114-r1.zip": ("20a7630f45873cdc1a30444306fdec023bba65e13f8e70ccc3c1dc962ed49e09", 1029),
    "bkl051-flat04-native-20261115-r1.zip": ("47014ba2941282886933572eeaca0eae1fb43bb14c92b3689c2855bf791c7210", 1085),
    "bkl051-flat05-native-20261115-r1.zip": ("3abbf79c05fef0c354fe033140b9ef75501135e838d5988c52f683f00949c715", 1059),
}


def candidate_members(archive, wanted_sizes, member_count):
    with ZipFile(archive) as zip_file:
        entries = zip_file.infolist()
        if len(entries) != member_count or len({e.filename for e in entries}) != member_count:
            raise ValueError("Sibling archive member inventory differs")
        for entry in entries:
            if entry.is_dir() or entry.file_size not in wanted_sizes:
                continue
            with zip_file.open(entry) as work:
                yield (hashlib.file_digest(work, "sha256").hexdigest(), entry.file_size), entry.filename


def main(root, folder):
    detail = json.loads((folder / "dettaglio-locale.json").read_bytes())
    unresolved = {(row["sha256"], row["byteLength"]) for row in detail
                  if not row["exactBytesAtOtherListedPath"] and not row["sameDigestListedInsideVerifiedArchive"]}
    sizes = {size for _, size in unresolved}
    locations = {}
    counts = {}
    for filename, (pin, expected_members) in PINS.items():
        coverage = Counter()
        with (root / "archives" / filename).open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != pin:
                raise ValueError("Sibling archive SHA-256 differs")
            stream.seek(0)
            for identity, member in candidate_members(stream, sizes, expected_members):
                if identity in unresolved:
                    coverage[identity] += 1
                    locations.setdefault(identity, []).append((filename, member))
        counts[filename] = dict(archiveSha256=pin, objectsLocated=len(coverage), matchingMembers=sum(coverage.values()))
    evidence = [dict(sha256=digest, byteLength=size, members=sorted(members))
                for (digest, size), members in sorted(locations.items())]
    with (folder / "mappa-privata-archivi.json").open("x", encoding="utf-8", newline="\n") as out:
        out.write(json.dumps(evidence, indent=2) + "\n")
    result = dict(schema="BKL051_BLU06_SIBLING_ARCHIVE_READBACK_V1", candidates=len(unresolved),
                  foundInSiblingArchives=len(locations), unresolvedAfterThisSearch=len(unresolved-locations.keys()),
                  byArchive=counts, restoredOrReplayed=False)
    with (folder / "riscontro-archivi.json").open("x", encoding="utf-8", newline="\n") as out:
        out.write(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
