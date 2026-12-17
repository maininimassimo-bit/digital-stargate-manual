"""Check the H-alpha-specific ESO footprint scope and preserve MAST service failures."""
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys

project,work,output=map(Path,sys.argv[1:])
pins={
    "eso-halfa-acquisizione.json":"2bf95765a1f1921670ce1c87da9e5482b514947c30f980d1326e5cba3662f102",
    "tap-caom-acquisizione.json":"295de626ce9680bf885366c063a3c3958a8d66c5097c17cc17747942b3fa3e88",
    "ssap-acquisizione.json":"f3d74d228c76679c41699f48416d66d6b0c72f834d46ef8687f2577712a352e8",
    "sia-audit.json":"8b3217eed5ddd5a8a3063dee97b90785071778884f1d5499add818c3457db04e",
}


def pinned(path,wanted):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=wanted:
        raise ValueError(f"Hash differs for {path.name}")
    return raw


def table(raw):
    return list(csv.DictReader(StringIO(raw.decode("utf-8-sig"))))


records={key:json.loads(pinned(work/key,value)) for key,value in pins.items()}
prior=project/"BKL046-NGC1850-archivi-impronta-coppia-20261204"
past_sha="ca25f1747b40db2fa4a398e20268061b229d2992643cb5cd93148d571b8d58ed"
comparison={}
for target in ("61","617"):
    old=table(pinned(prior/f"eso-{target}.csv",past_sha))
    manifest=records["eso-halfa-acquisizione.json"][target]
    new=table(pinned(work/f"eso-halfa-{target}.csv",manifest["sha256"]))
    before={entry["obs_publisher_did"] for entry in old}
    after={entry["obs_publisher_did"] for entry in new}
    if manifest["httpStatus"]!=200 or len(after)!=len(new) or len(before)!=20 or len(after)!=manifest["rowCount"]:
        raise ValueError("Unexpected ESO completeness or duplicate products")
    central=[entry for entry in new if float(entry["em_min"])<=6.5628e-7<=float(entry["em_max"])]
    comparison[target]={"quotedBandAngstrom":[6548,6584],"returned":len(new),
                        "containsTraditionalHaWavelength":len(central),
                        "instruments":sorted({entry["instrument_name"] for entry in new}),
                        "newPublicationIDs":sorted(after-before),"previousIDsMissing":sorted(before-after)}
    if "MUSE" not in comparison[target]["instruments"] or not central:
        raise ValueError("ESO expected positive control failed")
failures={}
for label,key,status_field in (
    ("tap","tap-caom-acquisizione.json","httpStatus"),("ssap","ssap-acquisizione.json","status"),
    ("siav2","sia-audit.json","httpStatus"),
):
    failures[label]={name:rec.get(status_field) if status_field in rec else
                      {"timeoutSeconds":rec.get("timeoutSeconds")} for name,rec in records[key].items()}
    if any(isinstance(status,int) and 200<=status<300 for status in failures[label].values()):
        raise ValueError("A successful MAST response needs spectral inventory")
report={"schema":"BKL046_NGC1850_HALPHA_PUBLIC_FOOTPRINT_AUDIT_V1",
        "manifestSha256":pins,"priorEsoCsvSha256":past_sha,"eso":comparison,"mast":failures,
        "mastFootprintCoverageResolved":False,"independentSpectrumVerified":False,"scientificClosures":0}
with output.open("x",encoding="utf-8",newline="\n") as out:
    json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
    out.write("\n")
print(json.dumps(comparison))
