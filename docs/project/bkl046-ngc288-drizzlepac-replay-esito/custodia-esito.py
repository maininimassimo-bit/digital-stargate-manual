"""Archive and re-read the complete verified NGC288 DrizzlePac result."""
import argparse
from hashlib import file_digest
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def main(root, destination):
    names = ("avvio-offline.json", "parametri.json", "associazioni.json",
             "posizioni.json", "leggi-esito.py", "confronto-dq4096.py",
             "verifica-maschere.py", "archivio-dq4096-baseline.json",
             "esito-guest.json", "confronto-dq4096.json", "riscontro-maschere.json",
             "drizzle-offline.log")
    files = {name: root / name for name in names}
    export = root / "export"
    receipt = json.loads(files["esito-guest.json"].read_bytes())
    for name, expected in receipt["files"].items():
        file = export / name
        if file.stat().st_size != expected["bytes"] or digest(file) != expected["sha256"]:
            raise ValueError(f"Export hash or size mismatch: {name}")
        files[f"export/{name}"] = file
    masks = json.loads(files["riscontro-maschere.json"].read_bytes())["visits"]
    if receipt["guestExit"] != 0 or set(masks) != {"j9l9ab010", "j9l9ad010"} or any(
            len(table) != 10 for table in masks.values()):
        raise ValueError("Both visits and twenty verified masks are required")
    if destination.exists() or destination.with_suffix(".json").exists():
        raise FileExistsError(destination)
    destination.parent.mkdir(exist_ok=True)
    partial = destination.with_suffix(".zip.partial")
    hashes = {name: digest(path) for name, path in sorted(files.items())}
    with ZipFile(partial, "x", ZIP_DEFLATED, compresslevel=1) as archive:
        for name, path in sorted(files.items()):
            archive.write(path, name)
    with ZipFile(partial) as archive:
        if len(archive.namelist()) != len(files) or set(archive.namelist()) != set(files):
            raise ValueError("Result archive inventory mismatch")
        for name in files:
            with archive.open(name) as entry:
                if file_digest(entry, "sha256").hexdigest() != hashes[name]:
                    raise ValueError(f"Archived digest mismatch: {name}")
    result = dict(archive=destination.name, bytes=partial.stat().st_size,
                  sha256=digest(partial), verifiedFiles=len(files), masks=20,
                  visits=sorted(masks), photometryQualified=False)
    partial.rename(destination)
    with destination.with_suffix(".json").open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, indent=2, sort_keys=True)
        out.write("\n")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    print(json.dumps(main(args.root, args.destination)))
