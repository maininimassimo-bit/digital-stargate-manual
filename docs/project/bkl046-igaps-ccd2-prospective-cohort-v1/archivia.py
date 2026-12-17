from hashlib import file_digest, sha256
import json
from pathlib import Path
from shutil import copyfileobj
import sys
from zipfile import ZipFile, ZIP_STORED

root = Path(__file__).resolve().parent
mirror = Path(sys.argv[1])
cohort_raw = (root/"coorte.json").read_bytes()
assert cohort_raw == (root/"coorte-replay.json").read_bytes()
cohort_pin = sha256(cohort_raw).hexdigest()
receipt_raw = (root/"acquisizione.json").read_bytes()
receipt = json.loads(receipt_raw)
assert receipt["cohortSha256"] == cohort_pin
headers = json.loads((root/"verifica-header.json").read_bytes())
assert headers["acquisitionSha256"] == sha256(receipt_raw).hexdigest()
assert headers["framesVerified"] == len(receipt["frames"]) == 64
assert headers["mapsVerified"] == len(receipt["confidence"]) == 4
assert headers["headerDatesAllMatch"] and headers["pixelArraysRead"] == 0
assert headers["mjdDivergentRuns"] == [374970,374973]
names = ["README.md","protocollo.json","coorte.json","coorte-replay.json","seleziona.py","acquisisci.py",
         "acquisizione.json","verifica-header.py","verifica-header.json","verifica-header-iniziale.py",
         "verifica-header-iniziale.json","archivia.py"]
for attempt in (1,2):
    names.extend(f"tentativo-metadati-{attempt}/{name}" for name in ("protocollo.json","seleziona.py","esito.json"))
pins = {name:sha256((root/name).read_bytes()).hexdigest() for name in names}
for folder,rows in (("frames",receipt["frames"]),("confmap",receipt["confidence"].values())):
    for row in rows:
        key = folder+"/"+row["file"]
        assert key not in pins
        pins[key] = row["sha256"]

def pin(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()

local = root/mirror.name
with ZipFile(local,"x",ZIP_STORED) as archive:
    for name,digest in pins.items():
        assert pin(root/name) == digest
        archive.write(root/name,name)
with local.open("rb") as source,mirror.open("xb") as output:
    copyfileobj(source,output,1024*1024)
archive_pin = pin(local)
assert pin(mirror) == archive_pin
for destination in (local,mirror):
    with ZipFile(destination) as archive:
        assert archive.namelist() == list(pins)
        for name,digest in pins.items():
            with archive.open(name) as raw:
                assert file_digest(raw,"sha256").hexdigest() == digest
report = dict(archiveSha256=archive_pin, archiveBytes=local.stat().st_size, files=len(pins),
              frames=64,maps=4,HReadback=True,KHostedVolumeReadback=True,pixelArraysRead=0,
              cohortSha256=cohort_pin, scientificClosure=False)
with (root/"custodia.json").open("x",encoding="ascii") as stream:
    json.dump(report,stream,sort_keys=True,indent=2)
print(json.dumps(report))
