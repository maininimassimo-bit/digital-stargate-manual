from hashlib import file_digest
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_STORED

base = Path(__file__).resolve().parent
custody = Path(r"U:\coordinatore-r4-bkl046\DSG-Shared-BKL046-F502N-campagne-indipendenti-v1")
support = Path(r"O:\BKL046-NGC104-controlli-positivi-v1")
pam = Path(r"O:\BKL046-NGC288-FLT-fotometria-v1")

def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()

def main():
    footprint = json.loads((base / "riscontro-impronte-f502n-storico.json").read_bytes())
    members = {
        f"trial/{p.name}": p for p in base.iterdir()
        if p.is_file() and (p.suffix in {".header", ".html", ".xml", ".py"} or
                             p.suffix == ".json" and not p.name.startswith("custodia"))
    }
    expected = {}
    for row in footprint["files"]:
        name = "trial/flc/" + row["leaf"]
        members[name] = base / "flc" / row["leaf"]
        expected[name] = row["sha256"]
    for name in ("verifica-geometria-flt.py", "verifica-astrometria.py", "concordanza-gaia.py",
                 "protocollo-astrometria-ngc104.json"):
        members[f"support/{name}"] = support / name
    for name in ("protocollo.json", "wfc1_newpam.fits", "wfc2_newpam.fits"):
        members[f"support/pam/{name}"] = pam / name
    members["support/gaia-dr3.csv"] = Path(r"O:\BKL046-NGC104-recupero-carica-validazione-v1\gaia-dr3.csv")
    assert all((base / f"riscontro-carica-{program}.json").is_file() for program in ("14398", "17656"))
    fingerprints = {name: digest(path) for name, path in sorted(members.items())}
    assert all(fingerprints[name] == pinned for name, pinned in expected.items())
    custody.mkdir(exist_ok=True)
    target = custody / "BKL046-F502N-campagne-indipendenti-v1.zip"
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
                   historicalArchivePhotometry=True, pixInsightStarted=False, scientificClosures=0)
    encoded = (json.dumps(receipt, indent=2, sort_keys=True) + "\n").encode()
    for folder in (custody, base):
        with (folder / "custodia-f502n-storico.json").open("xb") as stream:
            stream.write(encoded)
    print(receipt["zipSha256"], len(members), receipt["zipBytes"])

if __name__ == "__main__":
    main()
