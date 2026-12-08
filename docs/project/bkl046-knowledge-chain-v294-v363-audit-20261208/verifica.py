"""Verify the sequential BKL-046 knowledge and ledger against both physical archives."""
from hashlib import file_digest,sha1,sha256
import json
from pathlib import Path,PurePosixPath
import re
import sys
from zipfile import ZipFile


def digest(raw):
    return sha256(raw).hexdigest()


def safe_path(root, relative):
    pure=PurePosixPath(relative)
    assert not pure.is_absolute() and pure.parts and ".." not in pure.parts and "\\" not in relative
    return root.joinpath(*pure.parts)


def archived(root, row):
    path=safe_path(root,row["path"])
    version=row["version"]
    with path.open("rb") as stream:
        archive_sha=file_digest(stream,"sha256").hexdigest()
    outputs={}
    names={f"{kind}-v{version}.json":kind for kind in ("conoscenza","rendiconto")}
    with ZipFile(path) as archive:
        for record in archive.infolist():
            if record.is_dir():
                continue
            leaf=PurePosixPath(record.filename).name
            if leaf not in names:
                continue
            raw=archive.read(record)
            kind=names[leaf]
            if kind in outputs:
                assert outputs[kind]==raw,(version,record.filename)
            outputs[kind]=raw
    assert outputs.keys()=={"conoscenza","rendiconto"},path
    return outputs,archive_sha


def main(h,k,output):
    local=Path(__file__).parent
    remote=(local/"fonti.json").read_bytes()
    locations=(local/"archivi.json").read_bytes()
    contract=json.loads(remote)
    locator=json.loads(locations)
    assert contract["schema"]=="BKL046_KNOWLEDGE_CHAIN_REMOTE_CONTRACT_V1"
    assert (contract["first"],contract["last"])==(294,363)
    exact={}
    for entry in contract["entries"]:
        version,kind=entry["version"],entry["kind"]
        assert entry["file"]==f"{kind}-v{version}.json"
        assert re.fullmatch(r"docs/project/bkl046-rendiconto-v[0-9]+/[^/]+/[^/]+",entry["path"])
        assert entry["path"].endswith("/"+entry["file"])
        raw=(local/"fonti"/entry["file"]).read_bytes()
        assert len(raw)==entry["bytes"] and digest(raw)==entry["sha256"]
        assert sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==entry["gitBlob"]
        assert (version,kind) not in exact
        exact[version,kind]=raw
    assert set(exact)=={(n,kind) for n in range(294,364) for kind in ("conoscenza","rendiconto")}

    volumes={"H":h,"K":k}
    catalogs={label:{r["version"]:r for r in locator[label]} for label in volumes}
    assert all(len(entries)==71 and sorted(entries)==list(range(293,364)) for entries in catalogs.values())
    result={}
    pair_hashes={}
    for version in range(293,364):
        versions={}
        for label, root in volumes.items():
            entry=catalogs[label][version]
            files, archive_hash=archived(root,entry)
            versions[label]=dict(path=entry["path"],sha256=archive_hash)
            for kind, raw in files.items():
                if version==293:
                    if label=="H":
                        pair_hashes[version,kind]=digest(raw)
                    else:
                        assert digest(raw)==pair_hashes[version,kind]
                else:
                    assert raw==exact[version,kind],(version,label,kind)
                    pair_hashes[version,kind]=digest(raw)
        result[version]=dict(archive=versions,
            knowledge=pair_hashes[version,"conoscenza"],ledger=pair_hashes[version,"rendiconto"])
    expected_coverage=dict(criteria=14521,ownerCriteriaOpen=19,requirements=4920,
                            scientificAxesOpen=25,scientificClosures=0,scientificFamiliesOpen=7)
    for version in range(294,364):
        knowledge=json.loads(exact[version,"conoscenza"])
        ledger=json.loads(exact[version,"rendiconto"])
        assert knowledge["schema"].endswith(f"_V{version}") and ledger["schema"].endswith(f"_V{version}"),version
        assert knowledge["parentSha256"]==pair_hashes[version-1,"conoscenza"],version
        assert ledger["previousLedgerSha256"]==pair_hashes[version-1,"rendiconto"],version
        assert ledger["knowledgeSha256"]==pair_hashes[version,"conoscenza"],version
        assert ledger["coverage"]==expected_coverage,version
        assert len(ledger["axes"])==25 and all(row["open"] for row in ledger["axes"]),version
        assert len(ledger["ownerCriteria"])==19 and not ledger["finalKnowledgeAccepted"],version
        assert not ledger["completeGithubTransferVerified"],version

    report=dict(schema="BKL046_KNOWLEDGE_CHAIN_ARCHIVE_AUDIT_V1",
      remoteRef=contract["ref"],projectTree=contract["projectTree"],
      remoteFirst=294,remoteLast=363,remoteBlobCount=len(exact),
      verifiedKnowledgePredecessors=70,verifiedLedgerPredecessors=70,knowledgeLedgerLinks=70,
      firstArchiveAnchor=293,archivesVerifiedPerVolume=71,fullMilestoneTransferVerified=False,
      scope=expected_coverage,sourceContractSha256=digest(remote),
      locatorSha256=digest(locations),archives=result)
    with output.open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(report,writer,sort_keys=True,allow_nan=False,indent=2)
        writer.write("\n")


if __name__=="__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))