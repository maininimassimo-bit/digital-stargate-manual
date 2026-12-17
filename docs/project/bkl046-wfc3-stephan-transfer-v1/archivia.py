from hashlib import file_digest
import json
from pathlib import Path
from shutil import copyfileobj
import sys
from zipfile import ZIP_STORED, ZipFile

NAMES = (
    "README.md", "gaia-protocollo.json", "gaia-query.json", "gaia-catalogo.json", "gaia-acquisisci.py",
    "gaia-verifica.py", "gaia-riscontro.json", "gaia-replay.json", "protocollo.json", "protocollo.sha256", "catalogo.json", "acquisizione.json", "acquisisci.py", "misura.py",
    "riscontro.json", "replay.json", "trasferimento.py", "trasferimento.json",
    "UVIS1wfc3_map.fits", "UVIS2wfc3_map.fits", "wfc3uvis1_aper_007_syn.csv", "wfc3uvis2_aper_007_syn.csv",
)

def digest(path):
    with path.open("rb") as handle:
        return file_digest(handle, "sha256").hexdigest()

def main():
    root, destination = map(Path, sys.argv[1:])
    archive_name = "BKL046-WFC3-Stephan-v1.zip"
    acquisition = json.loads((root / "acquisizione.json").read_bytes())
    hashes = {name: digest(root / name) for name in NAMES}
    for record in acquisition["records"]:
        obs = record["observation"]
        entries = {f"{obs}-query.json": record["querySha256"], f"{obs}-products.json": record["productsSha256"]}
        entries.update({row["file"]: row["sha256"] for row in record["entries"]})
        for name, expected in entries.items():
            member = f"source/{name}"
            if digest(root / member) != expected:
                raise ValueError(f"Source differs: {member}")
            hashes[member] = expected
    dest = destination / archive_name
    local = root / archive_name
    destination.mkdir(exist_ok=True)
    if not local.exists() and not dest.exists():
        with ZipFile(local, "x", compression=ZIP_STORED) as output:
            for member in hashes:
                output.write(root / member, arcname=member)
    with ZipFile(local) as archived:
        if set(archived.namelist()) != set(hashes) or len(archived.namelist()) != len(hashes):
            raise ValueError("Archive member inventory differs")
        for member, expected in hashes.items():
            with archived.open(member) as handle:
                if file_digest(handle, "sha256").hexdigest() != expected:
                    raise ValueError(f"Archived bytes differ: {member}")
    if not dest.exists():
        with local.open("rb") as source, dest.open("xb") as output:
            copyfileobj(source, output, 1024 * 1024)
    fingerprint = digest(local)
    if digest(dest) != fingerprint:
        raise ValueError("Remote copy differs")
    receipt = dict(archive=archive_name, archiveBytes=local.stat().st_size, archiveSha256=fingerprint,
                   verifiedCopies=2, members=hashes)
    with (root / "custodia.json").open("x", encoding="utf-8", newline="\n") as output:
        json.dump(receipt, output, sort_keys=True, indent=2)
        output.write("\n")
    print(json.dumps({"archiveSha256": fingerprint, "members": len(hashes)}))

if __name__ == "__main__":
    main()

