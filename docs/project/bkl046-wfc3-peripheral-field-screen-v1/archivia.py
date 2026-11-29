from hashlib import file_digest, sha256
import json
from pathlib import Path
from shutil import copyfileobj
import sys
from zipfile import ZIP_DEFLATED, ZipFile

PROGRAMS = (14118, 14662, 13723, 16667)

def digest(path):
    with path.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()

def main():
    root, destination = map(Path, sys.argv[1:])
    raw = (root / "riscontro.json").read_bytes()
    if raw != (root / "replay.json").read_bytes():
        raise ValueError("Screening replay differs")
    inventory = json.loads((root / "intestazioni.json").read_bytes())
    result = json.loads(raw)
    names = ["README.md", "catalogo.py", "prodotti.py", "intestazioni.py", "seleziona.py", "archivia.py",
             "catalogo.json", "protocollo.json", "intestazioni.json", "riscontro.json", "replay.json"]
    for program in PROGRAMS:
        names.extend(f"{program}-{suffix}.json" for suffix in ("query", "observations", "products-query", "products"))
    hashes = {name: digest(root / name) for name in names}
    if hashes["intestazioni.json"] != result["headerInventorySha256"] or hashes["protocollo.json"] != result["protocolSha256"]:
        raise ValueError("Screening input fingerprints differ")
    for row in inventory["rows"]:
        name = f"headers/{row['observation']}.bin"
        actual = digest(root / name)
        if actual != row["headerSha256"] or name in hashes:
            raise ValueError(f"Header fingerprint or identity differs: {name}")
        hashes[name] = actual
    name = "BKL046-WFC3-campi-periferici-v1.zip"
    local, mirror = root / name, destination / name
    destination.mkdir(exist_ok=True)
    with ZipFile(local, "x", compression=ZIP_DEFLATED) as archive:
        for member in hashes:
            archive.write(root / member, member)
    with ZipFile(local) as archive:
        if set(archive.namelist()) != set(hashes) or len(archive.namelist()) != len(hashes):
            raise ValueError("Archive inventory differs")
        for member, expected in hashes.items():
            with archive.open(member) as payload:
                if file_digest(payload, "sha256").hexdigest() != expected:
                    raise ValueError(f"Archived content differs: {member}")
    with local.open("rb") as source, mirror.open("xb") as dest:
        copyfileobj(source, dest, 1024 * 1024)
    fingerprint = digest(local)
    if digest(mirror) != fingerprint:
        raise ValueError("H copy differs")
    receipt = dict(archive=name, archiveSha256=fingerprint, archiveBytes=local.stat().st_size,
                   verifiedCopies=2, members=hashes)
    with (root / "custodia.json").open("x", encoding="utf-8", newline="\n") as output:
        json.dump(receipt, output, sort_keys=True, indent=2)
        output.write("\n")
    print(json.dumps({"sha256": fingerprint, "members": len(hashes)}))

if __name__ == "__main__":
    main()

