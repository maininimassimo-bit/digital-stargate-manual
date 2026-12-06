"""Stage exact BLU06 dependency bytes under their content hashes without altering source paths."""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys
from zipfile import ZipFile

NATIVE = "bkl051-flat06-native-20261115-r1.zip"
NATIVE_PIN = "ef668a6098d119d648fd2e86bc9905a737c5fbfa16ada0c201f0c2f8d09fddd5"
MANIFEST_PIN = "2dd727ae92a1c72486808359249fa20c1b7e37dca3737b865c8db680749cf5f4"


def key(ref):
    return ref["sha256"], ref["byteLength"]


def valid(raw, oid):
    return len(raw) == oid[1] and hashlib.sha256(raw).hexdigest() == oid[0]


def main(root, folder, staging):
    report = json.loads((folder / "riscontro-archivi.json").read_bytes())
    pins = {name: data["archiveSha256"] for name, data in report["byArchive"].items()}
    pins[NATIVE] = NATIVE_PIN
    detail = json.loads((folder / "dettaglio-locale.json").read_bytes())
    manifest_path = root / "work/calibration-flat06-completed-evidence-gate-20261115-r1/ARCHIVE-MEMBERS.json"
    manifest_raw = manifest_path.read_bytes()
    if hashlib.sha256(manifest_raw).hexdigest() != MANIFEST_PIN:
        raise ValueError("Historic member manifest differs")
    originals = json.loads(manifest_raw)
    live, aliases, archived = {}, defaultdict(list), defaultdict(dict)
    for item in detail:
        oid = key(item)
        aliases[oid].append(item["path"])
        if item["status"] == "exact":
            live.setdefault(oid, item["path"])
    for item in originals:
        oid = key(item["source"])
        if oid in aliases and oid not in live:
            archived[NATIVE].setdefault(oid, item["member"])
    for record in json.loads((folder / "mappa-privata-archivi.json").read_bytes()):
        oid = key(record)
        name, member = record["members"][0]
        if oid not in aliases or oid in live:
            raise ValueError("Unexpected archive lookup key")
        archived[name][oid] = member

    staging.mkdir()
    objects = staging / "objects"
    objects.mkdir()
    restored = {}

    def stage(oid, payload, kind):
        if not valid(payload, oid) or oid in restored:
            raise ValueError(f"Object changed or duplicate: {oid[0]}")
        file = objects / oid[0]
        with file.open("xb") as target:
            target.write(payload)
        if not valid(file.read_bytes(), oid):
            raise ValueError(f"Staged reread differs: {oid[0]}")
        restored[oid] = kind

    for oid, path in sorted(live.items()):
        stage(oid, Path(path).read_bytes(), "listedPath")
    for archive_name, records in sorted(archived.items()):
        with (root / "archives" / archive_name).open("rb") as source:
            if hashlib.file_digest(source, "sha256").hexdigest() != pins[archive_name]:
                raise ValueError(f"Archive changed: {archive_name}")
            source.seek(0)
            with ZipFile(source) as bundle:
                for oid, member in sorted(records.items()):
                    stage(oid, bundle.read(member), "verifiedArchive")
    mapping = [dict(sha256=oid[0], byteLength=oid[1], historicPaths=sorted(paths),
                    stagedFrom=restored.get(oid)) for oid, paths in sorted(aliases.items())]
    with (staging / "mappa-locale.json").open("x", encoding="utf-8", newline="\n") as out:
        out.write(json.dumps(mapping, indent=2) + "\n")
    result = dict(schema="BKL051_BLU06_ISOLATED_BYTE_RECONSTRUCTION_V1", expectedObjects=len(aliases),
                  exactStagedObjects=len(restored), stagedBytes=sum(size for _, size in restored),
                  expectedHistoricAliases=sum(map(len, aliases.values())),
                  aliasesMappedToStagedBytes=sum(len(aliases[oid]) for oid in restored),
                  unstagedObjects=len(aliases.keys() - restored.keys()),
                  historicPathsRecreated=False, nativeReplay=False)
    with (staging / "riscontro-ripristino.json").open("x", encoding="utf-8", newline="\n") as out:
        out.write(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result))


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
