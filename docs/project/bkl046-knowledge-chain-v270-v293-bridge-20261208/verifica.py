"""Join the established historical audit to the modern ledger and validate storage."""
from hashlib import file_digest,sha1,sha256
import json
from pathlib import Path,PurePosixPath
import shutil
import sys
from zipfile import ZipFile


def sha(raw):
    return sha256(raw).hexdigest()


def path_in(root, leaf):
    path=PurePosixPath(leaf)
    assert not path.is_absolute() and ".." not in path.parts and "\\" not in leaf
    return root.joinpath(*path.parts)


def read_zip(path, version):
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


def main(h,k,output,mode=None):
    assert mode in (None,"--copy-missing")
    root=Path(__file__).parent
    remote=(root/"fonti.json").read_bytes()
    locators=(root/"archivi.json").read_bytes()
    contract=json.loads(remote)
    locator=json.loads(locators)
    assert contract["schema"]=="BKL046_KNOWLEDGE_CHAIN_REMOTE_CONTRACT_V1"
    assert (contract["first"],contract["last"])==(270,293)
    expected={}
    for entry in (*contract["entries"],*contract["anchors"]):
        version,kind=entry["version"],entry["kind"]
        assert entry["file"]==f"{kind}-v{version}.json"
        assert entry["path"].endswith("/"+entry["file"])
        raw=(root/"fonti"/entry["file"]).read_bytes()
        assert len(raw)==entry["bytes"] and sha(raw)==entry["sha256"]
        assert sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==entry["gitBlob"]
        assert (version,kind) not in expected
        expected[version,kind]=raw
    assert set(expected)=={(n,kind) for n in range(269,295) for kind in ("conoscenza","rendiconto")}
    scope=dict(criteria=14521,ownerCriteriaOpen=19,requirements=4920,
               scientificAxesOpen=25,scientificClosures=0,scientificFamiliesOpen=7)
    for version in range(270,295):
        knowledge=json.loads(expected[version,"conoscenza"])
        ledger=json.loads(expected[version,"rendiconto"])
        assert knowledge["parentSha256"]==sha(expected[version-1,"conoscenza"]),version
        assert ledger["previousLedgerSha256"]==sha(expected[version-1,"rendiconto"]),version
        assert ledger["knowledgeSha256"]==sha(expected[version,"conoscenza"]),version
        assert ledger["coverage"]==scope,version
        assert not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"],version

    archived={}
    sources={}
    copies=[]
    for label,base in (("H",h),("K",k)):
        selection=locator[label]
        assert [row["version"] for row in selection]==list(range(270,294))
        matches={}
        for row in selection:
            version=row["version"]
            if version==270:
                assert row["path"]=="BKL046-audit-consegna-v270-v1.zip"
            path=path_in(base,row["path"])
            if label=="K" and mode=="--copy-missing" and not path.exists():
                sources[version][1].seek(0)
                with path.open("xb") as writer:
                    shutil.copyfileobj(sources[version][1],writer)
                copies.append(dict(version=version,archive=row["path"]))
            values, archive_sha=read_zip(path,version)
            for kind, raw in values.items():
                assert raw==expected[version,kind],(version,label,kind)
            matches[version]=dict(path=row["path"],sha256=archive_sha)
            if label=="H" and mode=="--copy-missing":
                sources[version]=(path,path.open("rb"))
        archived[label]=matches
    for _,file in sources.values():
        file.close()
    assert all(archived["H"][n]["sha256"]==archived["K"][n]["sha256"]
               for n in range(270,294))
    report=dict(schema="BKL046_KNOWLEDGE_CHAIN_BRIDGE_AUDIT_V1", remoteRef=contract["ref"],
      historicalAnchor=269, remoteFirst=270, remoteLast=293, modernAnchor=294,
      verifiedRemoteBlobs=len(expected), archivesVerifiedPerVolume=24,
      knowledgePredecessors=25,ledgerPredecessors=25,archives=archived,
      sourceContractSha256=sha(remote),locatorSha256=sha(locators),scope=scope,
      fullMilestoneTransferVerified=False)
    if mode is not None:
        report["copiesMade"]=copies
    with output.open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(report,writer,sort_keys=True,allow_nan=False,indent=2)
        writer.write("\n")


if __name__=="__main__":
    main(*(Path(arg) for arg in sys.argv[1:4]),*sys.argv[4:])