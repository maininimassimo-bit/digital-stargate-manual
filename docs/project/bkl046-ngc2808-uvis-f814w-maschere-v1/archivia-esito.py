from hashlib import file_digest
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_STORED

base = Path(__file__).resolve().parent
destination = Path(r"U:\coordinatore-r4-bkl046\DSG-Shared-BKL046-NGC2808-F814W-UVIS-maschere-v1")

def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()

def main():
    guest = base / "esito-guest.json"
    report = base / "riscontro-flusso-uvis-maschere.json"
    guest_data = json.loads(guest.read_bytes())
    science = json.loads(report.read_bytes())
    assert guest_data["guestExit"] == 0 and guest_data["maskFiles"] == 8
    assert science["maskReceiptSha256"] == digest(guest)
    assert science["scientificClosures"] == 0
    members = {
        name: base / name for name in (
            "avvio.json", "inputs.json", "custodia-protocollo.json", "replay.py", "run.sh",
            "leggi-esito.py", "verifica-flusso-uvis-maschere.py", "archivia-esito.py",
            "esito-guest.json", "riscontro-flusso-uvis-maschere.json", "uvis-mask-serial.log"
        )
    }
    for name, pinned in guest_data["manifest"].items():
        path = base / "export" / name
        assert digest(path) == pinned, name
        members[f"export/{name}"] = path
    fingerprints = {name: digest(path) for name, path in sorted(members.items())}
    assert (destination / "UVIS-F814W-protocollo-maschere.zip").is_file()
    target = destination / "UVIS-F814W-esito-maschere.zip"
    with ZipFile(target, "x", compression=ZIP_STORED) as archive:
        for name, path in sorted(members.items()):
            archive.write(path, name)
    with ZipFile(target) as archive:
        assert sorted(archive.namelist()) == sorted(members)
        for name, pinned in fingerprints.items():
            with archive.open(name) as stream:
                assert file_digest(stream, "sha256").hexdigest() == pinned, name
    receipt = dict(archive=target.name, physicalVolume="H", mappedVolume="U",
                   zipBytes=target.stat().st_size, zipSha256=digest(target), members=fingerprints,
                   pixInsightStarted=False, scientificClosures=0)
    encoded = (json.dumps(receipt, indent=2, sort_keys=True) + "\n").encode()
    for folder in (destination, base):
        with (folder / "custodia-esito-maschere.json").open("xb") as stream:
            stream.write(encoded)
    print(receipt["zipSha256"], len(members), receipt["zipBytes"])

if __name__ == "__main__":
    main()
