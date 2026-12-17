import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parent
catalog = json.loads((root / "fonti.json").read_bytes())
anchors = {
    "conoscenza-v91": "052cbdb71b8a5e8426f22a75382ffe140d7cd4d413f0fa250667e5fcf51c1200",
    "conoscenza-v93": "bd4ba4a63b9edb92e8ba7dddd65573ce1a298738094a6cf0b5be8f061f6ef186",
    "rendiconto-v92": "ec4d6edc1b1ee46d1701d145e2bfb395d3a5607b709f987564ded5f4544009e2",
    "rendiconto-v93": "b8cc1c1cf3523361dab47e7391dae0e6be018dc1df92e119aa40f54d36f1e11f",
}


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


hashes, docs = {}, {}
for row in catalog["entries"]:
    key = f'{row["kind"]}-v{row["version"]}'
    require(key not in docs and row["file"] == key + ".json", key)
    data = (root / "fonti" / row["file"]).read_bytes()
    blob = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
    digest = hashlib.sha256(data).hexdigest()
    require((len(data), blob, digest) == (row["bytes"], row["gitBlob"], row["sha256"]), key)
    hashes[key], docs[key] = digest, json.loads(data)

expected = {f"rendiconto-v{n}" for n in range(74, 94)}
expected |= {f"conoscenza-v{n}" for n in (*range(76, 92), 93)}
require(set(docs) == expected, "catalog coverage")
require({key: hashes[key] for key in anchors} == anchors, "v93-v270 audit anchors")
links = []


def link(child, field, parent):
    value = docs[child]
    for part in field.split("."):
        value = value[part]
    require(value == hashes[parent], (child, field, parent))
    links.append({"from": child, "field": field, "to": parent, "sha256": value})


for n in range(75, 92):
    link(f"rendiconto-v{n}", "parentLedgerSha256", f"rendiconto-v{n-1}")
for n in range(76, 92):
    link(f"conoscenza-v{n}", "parentLedger.sha256", f"rendiconto-v{n-1}")
link("rendiconto-v92", "sources.ledger.sha256", "rendiconto-v91")
link("rendiconto-v92", "sources.knowledge.sha256", "conoscenza-v91")
link("rendiconto-v93", "sources.previous.sha256", "rendiconto-v92")
link("rendiconto-v93", "sources.knowledge.sha256", "conoscenza-v91")
link("rendiconto-v93", "sources.ledger.sha256", "rendiconto-v91")
link("rendiconto-v93", "knowledgeAddendumSha256", "conoscenza-v93")
link("conoscenza-v93", "baselineSource.sha256", "conoscenza-v91")

result = {
    "schema": "BKL046_EARLY_LEDGER_AUDIT_V1",
    "sourceRef": catalog["ref"],
    "verifiedBlobs": len(docs),
    "verifiedLinks": len(links),
    "verifiedAuditAnchors": anchors,
    "links": links,
    "v74PredecessorOutsideThisAudit": {
        "field": "parentV72Sha256",
        "sha256": docs["rendiconto-v74"]["parentV72Sha256"],
    },
    "scientificClosuresAdded": 0,
    "nativeTrialsStarted": 0,
}
print(json.dumps(result, indent=2))
