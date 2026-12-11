from base64 import b64decode
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest,sha1,sha256
from pathlib import Path
from subprocess import check_output
from zipfile import ZipFile,ZIP_DEFLATED
import json,sys

REPO="maininimassimo-bit/digital-stargate-manual"
COVERAGE=dict(requirements=4920,criteria=14521,ownerCriteriaOpen=19,scientificAxesOpen=25,
              scientificFamiliesOpen=7,scientificClosures=0)
PREV_COMMIT = "8e8e0e86a61b446a054d5873ce0d609ef7de394e"
PREV_LEDGER = "1c7fd088dbb41a5c2c3df31c2cfbc4f5a872fff1f723d1e0709be285d316b0e2"
PREV_KNOWLEDGE = "432ba5b2a297b50202204c91c5d424b90f930ebf1cdf2c730a827d32c1e7f77b"
BASE_KNOWLEDGE = "65511eaafd15af1ea7c7f07cdd90d7947d622b6d6f88b31f022e9ac2399c4c0d"
AXES = {"DIFFUSE_BACKGROUND/1", "DIFFUSE_BACKGROUND/3"}
# Git commit, report path, local folder suffix, archive name suffix, member path, H subdirectory, archive SHA256.
SOURCES = {
    "referenceReversal": (
        "c2f4e38e301a6aa0a921ab2b43cb309da954791c", "bkl046-ic1805-diffuse-reference-reversal-v1/riscontro.json",
        "fondo-inversione-v1", "fondo-inversione-v1", "riscontro.json", "DSG-Shared-BKL046-IC1805-fondo-inversione-v1",
        "3b450fc7b561dd0aac02397cba075715a2b59997a1d87ed6f43351c2b90382ae"),
    "knownSignalExclusion": (
        "75ab0c8289a696a95473db6faf311fbfc7a0f248", "bkl046-ic1805-diffuse-known-mask-support-v1/riscontro.json",
        "fondo-supporto-maschera-v1", "fondo-supporto-maschera-v1", "riscontro.json", "DSG-Shared-BKL046-IC1805-fondo-supporto-maschera-v1",
        "4a8fab6441bbdbc5a2f1a6e96fb5e8abc8c231adb8fe1fffdc64faa6c0c54373"),
    "externalHalphaProvenance": (
        "d65925e91761eabeae4ac876b32a1340a4987bad", "bkl046-ic1805-external-halpha-provenance-v1/provenienza-geometria.json",
        "Halpha-esterno-v1", "provenienza-Halpha-v1", "provenienza-geometria.json", "",
        "5cbe5d56939fb198d28b3898e05ce86acbac7512a0cb3258dbfb8b90b2e0351f"),
    "iphasCoverage": (
        "324a33370cc688a5a85455330ed26da855b55f28", "bkl046-ic1805-iphas-coverage-v1/riscontro.json",
        "IPHAS-v1", "IPHAS-copertura-v1", "riscontro.json", "",
        "d5b4ec940cffeba32058f69531655461c23c0371669e4e1013c48e5b0163dc1e"),
    "igapsConfidence": (
        "0f7388034513be3c2773a2e8772fa8d6d55d3ead", "bkl046-ic1805-igaps-detector-confidence-v1/riscontro-finale.json",
        "IGAPS-v1", "IGAPS-confidenza-v1", "riscontro-finale.json", "",
        "1c18da11974d76467100507a2e2f0bdddb910f6765f39ffca25a0b659b11edb7"),
    "samePointingEpochTransfer": (
        "89ddc47344c0ad887dde4fad02d025ec10d96f38", "bkl046-ic1805-igaps-continuum-transfer-v1/riscontro-verificato.json",
        "IGAPS-continuo-v1", "IGAPS-continuo-v1", "analysis/riscontro-verificato.json", "",
        "4bcd5129b30cbcaf003d71360efdfa203fb87edf3cc00a61802054a8c077efdb"),
    "heldoutPointingTransfer": (
        "ccf629e7df77926415851da18822cba161a49301", "bkl046-ic1805-igaps-heldout-field-transfer-v1/riscontro.json",
        "IGAPS-trasferimento-v1", "IGAPS-trasferimento-v1", "analysis/riscontro.json", "",
        "4fdb937dd3e9d0acc1ed81b30a558e3d9c4d451a23533ae5cccc6668865f13f4"),
}
ANCHORS = {
    "ledgerV101": (PREV_COMMIT, "bkl046-residual-evidence-v101/rendiconto-v101.json"),
    "knowledgeV101": (PREV_COMMIT, "bkl046-residual-evidence-v101/conoscenza-v101.json"),
}

def sha(raw):
    return sha256(raw).hexdigest()

def encode(value):
    return (json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()

def put(path,raw):
    if path.exists():
        if path.read_bytes()!=raw:
            raise ValueError(f"Replay differs: {path}")
    else:
        with path.open("xb") as f:
            f.write(raw)

def acquire(key,oid,path,capture,offline):
    leaf=capture/(key+".json")
    if leaf.exists() and offline:
        record=json.loads(leaf.read_bytes())
    elif offline:
        raise FileNotFoundError(leaf)
    else:
        meta=json.loads(check_output(["gh","api",f"repos/{REPO}/contents/docs/project/{path}?ref={oid}"]))
        if meta["path"]!="docs/project/"+path:
            raise ValueError("Git path differs")
        blob=meta if meta.get("encoding")=="base64" else json.loads(check_output(
            ["gh","api",f"repos/{REPO}/git/blobs/{meta['sha']}"]))
        record=dict(commit=oid,path=path,gitBlob=meta["sha"],content=blob["content"].replace("\n",""))
        put(leaf,encode(record))
    if (record["commit"],record["path"])!=(oid,path):
        raise ValueError(f"Captured path differs: {key}")
    raw=b64decode(record["content"],validate=True)
    blob_id=sha1(f"blob {len(raw)}\0".encode()+raw,usedforsecurity=False).hexdigest()
    if blob_id!=record["gitBlob"]:
        raise ValueError(f"Git blob digest differs: {key}")
    return raw,dict(commit=oid,path="docs/project/"+path,sha256=sha(raw),gitBlob=blob_id)


def file_sha(path):
    with path.open("rb") as handle:
        return file_digest(handle, "sha256").hexdigest()


def verify_source(item, volume, mirror, raw):
    _, _, suffix, zip_suffix, member, h_sub, expected = item
    archive = "BKL046-IC1805-" + zip_suffix + ".zip"
    local = volume / ("BKL046-IC1805-" + suffix) / archive
    remote = mirror / h_sub / archive
    for path in (local, remote):
        if file_sha(path) != expected:
            raise ValueError(f"Archive hash differs: {path}")
        with ZipFile(path) as stored:
            if stored.namelist().count(member) != 1 or stored.read(member) != raw:
                raise ValueError(f"Archived report differs: {path}")
    return expected


def main():
    root, volume, mirror = map(Path, sys.argv[1:4])
    flag = sys.argv[4]
    if flag not in ("online", "offline"):
        raise ValueError("Expected online or offline")
    capture = root / "git"
    capture.mkdir(exist_ok=True)
    refs = {**ANCHORS, **SOURCES}
    with ThreadPoolExecutor(max_workers=4) as pool:
        captures = dict(zip(refs, pool.map(lambda kv: acquire(
            kv[0], *kv[1][:2], capture, flag == "offline"), refs.items()), strict=True))
    old_raw, _ = captures["ledgerV101"]
    old_knowledge, _ = captures["knowledgeV101"]
    if sha(old_raw) != PREV_LEDGER or sha(old_knowledge) != PREV_KNOWLEDGE:
        raise ValueError("Prior delivery anchors changed")
    past, old = json.loads(old_raw), json.loads(old_knowledge)
    if (past["coverage"] != COVERAGE or past["knowledgeSha256"] != PREV_KNOWLEDGE
            or old["baseDeliverySha256"] != BASE_KNOWLEDGE
            or past["finalKnowledgeAccepted"] or past["completeGithubTransferVerified"]
            or len(past["axes"]) != COVERAGE["scientificAxesOpen"]
            or len(past["ownerCriteria"]) != COVERAGE["ownerCriteriaOpen"]
            or not all(row["open"] for row in past["axes"])
            or not all(row["status"] == "NOT_YET_SATISFIED" for row in past["ownerCriteria"])):
        raise ValueError("Residual classification or delivery state changed")

    docs, pins = {}, {}
    for k, item in SOURCES.items():
        raw, pin = captures[k]
        docs[k] = json.loads(raw)
        if docs[k]["nativeExecutions"] != 0 or docs[k].get("scienceClosures", docs[k].get("scientificClosures")) != 0:
            raise ValueError(f"Closure scope changed: {k}")
        pins[k] = dict(pin, archiveSha256=verify_source(item, volume, mirror, raw))
    reversal = docs["referenceReversal"]["summary"]
    mask = docs["knownSignalExclusion"]["summary"]
    nasa = docs["externalHalphaProvenance"]
    ips = docs["iphasCoverage"]["groups"]["Halpha+r"]
    conf = docs["igapsConfidence"]
    same = docs["samePointingEpochTransfer"]
    test = docs["heldoutPointingTransfer"]
    compared = [r for r in test["comparisons"] if r["state"] == "SCORED"]
    if (reversal["cases"] != 504 or sum(reversal["jointTransitions"].values()) != 504
            or sum(x["evaluableBothDirections"] for x in mask) != 432
            or nasa["totalCells"] != 192 or nasa["vtssPassesSpatialMinimum"]
            or not ips["passesGeometryMinimum"] or not conf["results"]["80"]["meetsSpatialMinimum"]
            or same["commonCalibrators"] != same["trainingStars"] + same["heldoutStars"]
            or len(test["comparisons"]) != 12 or len(compared) != 8):
        raise ValueError("Unexpected IC1805 scope")
    knowledge = dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V102", baseVersion=old["baseVersion"],
                     baseDeliverySha256=BASE_KNOWLEDGE, baseLocatorSha256=old["baseLocatorSha256"],
                     parentSha256=PREV_KNOWLEDGE, finalKnowledgeAccepted=False, scientificClosures=0,
                     axes=sorted(AXES), sourcePins=pins,
                     findings=dict(IC1805=dict(referenceReversal=reversal,
                         knownSignalExclusion=mask, externalHalphaProvenance=nasa,
                         iphasJointAvailability=ips, igapsConfidence80=dict(
                             pairs=len(conf["pairs"]), fields=conf["uniqueFields"], **conf["results"]["80"]),
                         stellarTransfer=dict(commonCalibrators=same["commonCalibrators"],
                             heldoutStars=same["heldoutStars"], colorDiagnostics=same["colorDiagnostics"],
                             centeredDiffuseComparison=same["diffuseComparison"]),
                         heldoutPointingTransfer=dict(uniqueHeldoutStars=test["uniqueHeldoutStars"],
                             comparisons=test["comparisons"], diffuse=test["diffuse"]))),
                     remaining=[
                         "Repeat relative and absolute diffuse-continuum assessment on independent fields under a separate frozen signal conservation protocol.",
                         "Verify tile seams, continuum color and recovery of diffuse morphology and flux on separate data and in admitted native reproductions.",
                         "Complete independent launcher reviews and admissible native controls.",
                         "Preserve open Owner criteria pending verified final knowledge file and complete authorized GitHub transfer."])
    kn = encode(knowledge)
    ledger = dict(past, schema="BKL046_RESIDUAL_EVIDENCE_V102_ADDENDUM",
                  previousLedgerSha256=PREV_LEDGER, knowledgeSha256=sha(kn),
                  additionalSourcePinsV102=pins, anchoredSourcesV102={k:captures[k][1] for k in ANCHORS},
                  axes=[dict(row, additionalEvidenceV102=list(pins) if row["id"] in AXES else [])
                        for row in past["axes"]],
                  ownerCriteria=[dict(row, additionalEvidenceV102=["knowledgeAddendumV102"] if row["id"] in {
                      "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_03",
                      "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_04"} else []) for row in past["ownerCriteria"]])
    if {r["id"] for r in ledger["axes"] if r["additionalEvidenceV102"]} != AXES:
        raise ValueError("Axis mapping differs")
    put(root / "conoscenza-v102.json", kn)
    put(root / "rendiconto-v102.json", encode(ledger))
    names = ("README.md", "consolida-v102.py", "conoscenza-v102.json", "rendiconto-v102.json")
    entries = {name:(root/name).read_bytes() for name in names}
    entries.update({p.relative_to(root).as_posix():p.read_bytes() for p in sorted(capture.glob("*.json"))})
    archive = root / "BKL046-rendiconto-v102.zip"
    if not archive.exists():
        with ZipFile(archive, "x", ZIP_DEFLATED) as stored:
            for name, raw in entries.items():
                stored.writestr(name, raw)
    bundle = archive.read_bytes()
    remote = mirror / archive.name
    put(remote, bundle)
    for path in (archive, remote):
        with ZipFile(path) as stored:
            if stored.namelist() != list(entries) or any(stored.read(n) != data for n,data in entries.items()):
                raise ValueError(f"Archive replay differs: {path}")
    put(root / "custodia.json", encode(dict(archive=archive.name, sha256=sha(bundle), verifiedCopies=2,
        members={name:sha(raw) for name,raw in entries.items()})))
    print(json.dumps(dict(mode=flag, archiveSha256=sha(bundle), verifiedSources=len(pins),
                          coveredAxes=sorted(AXES), closureScope=COVERAGE)))


if __name__ == "__main__":
    main()
