from hashlib import sha256
import json
from pathlib import Path
import stat
import sys
import zipfile

root, renderer, physical, output = map(Path, sys.argv[1:])
operation = "BKL046_VARIABLE15_CFA_PROJECTIVE_DSG_SHARED_001"
prefix = "BKL046-Variable15-"
suffix = "-20261203"
stages = (
    "copertura-nativa", "diagnostica-bridge", "finestra-R4-replica", "fixture-binding",
    "fixture-proiettiva", "fixture-riferimento-Square", "payload-bridge", "PJSR-bridge",
    "postuscita", "preflight-custode-replica", "preflight-launcher", "produttore-campioni",
    "renderer", "storage-bridge", "storage-R4-replica", "supervisore-sigilli",
    "ticket-avvio", "verifica-ricevuta",
)
pins = {
    "renderer/subject.json": "6bf96a2697b49cf4dc31cd0cc37f88193c061a3a68dfd99d7928a9a674decdc7",
    "ticket-avvio/manifest-candidato.json": "f1bc461590fb82acb7412450d5e923e341dbd6a503d9810860fb82bc5f69badd",
    "fixture-binding/binding.json": "1ed958186e6395c754cbc3cc2ded6433d1b73699f65c56e39f0441ef0c8187ec",
    "fixture-proiettiva/fixture.zip": "47581e2337bd18aa047e7bd95bfb796f98da930a770d426ee5e16cf005a90728",
    "fixture-riferimento-Square/previsioni.zip": "6c6b3b0efb09bd6689c0e18faab410ab1c6b60ece143e68f75b7c11ab0030a90",
}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(raw):
    return sha256(raw).hexdigest()


def read(path):
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and not before.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
            and 0 < before.st_size <= 4_194_304, f"Bad input: {path.name}")
    with path.open("rb") as stream:
        raw = stream.read(before.st_size+1)
    after = path.lstat()
    require(len(raw) == before.st_size and all(getattr(before, field) == getattr(after, field)
            for field in ("st_dev", "st_ino", "st_size", "st_mtime_ns", "st_ctime_ns")),
            f"Input changed: {path.name}")
    return raw


def encode(data):
    return (json.dumps(data, sort_keys=True, indent=2) + "\n").encode()


members = {}
mirrored = 0
for stage in stages:
    dirname = prefix + stage + suffix
    source = root/dirname
    for item in sorted(source.rglob("*")):
        require(not item.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT,
                f"Unexpected link: {item.name}")
        if item.is_dir():
            continue
        rel = item.relative_to(source)
        name = f"{stage}/{rel.as_posix()}"
        members[name] = read(item)
        prior = physical/dirname/rel
        if prior.exists():
            require(read(prior) == members[name], f"Physical mirror differs: {name}")
            mirrored += 1
for name, expected in pins.items():
    require(digest(members[name]) == expected, f"Frozen input differs: {name}")

subject = json.loads(members["renderer/subject.json"])
candidate = json.loads(members["ticket-avvio/manifest-candidato.json"])
require(subject["operation"] == candidate["operation"] == operation and candidate["build"] == 1719,
        "Operation or build differs")
for name, expected in subject["memberSha256"].items():
    raw = read(renderer/name)
    require(digest(raw) == expected, f"Renderer module differs: {name}")
    members[f"renderer-modules/{name}"] = raw
for name, value in candidate["modules"].items():
    raw = read(root/value["source"])
    require(digest(raw) == value["sha256"], f"Candidate source differs: {name}")
    members[f"ticket-candidate-modules/{name}"] = raw

preflight = json.loads(members["preflight-custode-replica/riscontro.json"])
postexit = json.loads(members["postuscita/riscontro.json"])
require(preflight["isolatedReadyAcknowledged"] and preflight["concurrentIsolatedGuardianRefused"]
        and not preflight["canonicalAdmission"] and not postexit["canonicalAdmission"]
        and postexit["nativeScientificExecutions"] == 0, "Evidence scope differs")

review = {
    "schema": "BKL046_VARIABLE15_REVIEW_DOSSIER_V1",
    "operation": operation, "pixInsightBuild": candidate["build"],
    "state": "OFFLINE_DOSSIER_NOT_DEPLOYMENT_AUTHORIZATION",
    "stages": list(stages), "priorPhysicalCopiesCompared": mirrored,
    "coordinatorSha256": preflight["coordinatorSha256"],
    "checksStillRequired": [
        "Integrate and qualify production custody with all runtime and approval pins",
        "Independent ARB followed by RQ on the final launch subject",
        "Reconcile the retained MARS reservation and obtain canonical R4 admission",
        "Run the declared Variable15 scientific protocol and verify native data and release",
    ],
    "members": {path: {"bytes": len(raw), "sha256": digest(raw)} for path, raw in sorted(members.items())},
}
record = encode(review)
archive = output/"fascicolo.zip"
with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as package:
    for name, raw in sorted({**members, "soggetto-revisione.json": record}.items()):
        entry = zipfile.ZipInfo(name)
        entry.compress_type = zipfile.ZIP_DEFLATED
        package.writestr(entry, raw)
with zipfile.ZipFile(archive) as package:
    require(package.namelist() == sorted([*members, "soggetto-revisione.json"]), "Archive scope differs")
    for name, raw in members.items():
        require(package.read(name) == raw, f"Archive readback differs: {name}")
    require(package.read("soggetto-revisione.json") == record, "Review manifest readback differs")
with (output/"soggetto-revisione.json").open("xb") as stream:
    stream.write(record)
result = {
    "archiveSha256": digest(archive.read_bytes()), "manifestSha256": digest(record),
    "membersVerified": len(members), "priorPhysicalCopiesCompared": mirrored,
    "canonicalAdmission": False, "nativeScientificExecutions": 0,
    "reviewApproved": False,
}
with (output/"riscontro.json").open("xb") as stream:
    stream.write(encode(result))
