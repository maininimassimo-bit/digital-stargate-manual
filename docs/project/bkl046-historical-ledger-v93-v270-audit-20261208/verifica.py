"""Audit historical knowledge and ledger links by content hash, including revisions."""
from collections import Counter
from hashlib import sha1,sha256
import json
from pathlib import Path
import sys


def digest(raw):
    return sha256(raw).hexdigest()


def read(root, records, group):
    output=[]
    for entry in records:
        version,kind=entry["version"],entry["kind"]
        assert entry["file"]==f"{kind}-v{version}.json"
        raw=(root/entry["file"]).read_bytes()
        assert len(raw)==entry["bytes"] and digest(raw)==entry["sha256"]
        assert sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==entry["gitBlob"]
        output.append(dict(version=version,kind=kind,group=group,sha256=entry["sha256"],
                           gitBlob=entry["gitBlob"],path=entry["path"],data=json.loads(raw)))
    return output


def main(root, output):
    local=Path(__file__).parent
    raw=(local/"fonti.json").read_bytes()
    assert digest(raw)=="123a729f1f7b6e322759083464a0090ee798ffa33d443a79742df788fc1b077a"
    contract=json.loads(raw)
    assert contract["schema"]=="BKL046_HISTORICAL_LEDGER_REMOTE_CONTRACT_V1"
    current=read(root/"fonti",contract["entries"],"auditedHead")
    variants=read(root/"varianti",contract["historicalVariants"],"historicalCommit")
    assert len(current)==359 and len(variants)==2
    record={(r["version"],r["kind"]):r for r in current}
    assert len(record)==len(current)
    objects={r["sha256"]:r for r in (*current,*variants)}
    assert len(objects)==len(current)+len(variants)
    assert all((n,k) in record for n in range(93,271) for k in ("conoscenza","rendiconto"))
    historical={r["kind"]:r for r in variants}
    assert set(historical)=={"conoscenza","rendiconto"} and all(r["version"]==105 for r in variants)
    assert all(r["sha256"]!=record[105,kind]["sha256"] for kind,r in historical.items())
    matched_archive_variants=[row["version"] for row in contract["entries"]
                             if row.get("historicArchiveBlob") and row["historicArchiveBlob"]!=row["gitBlob"]]
    assert matched_archive_variants==[105]
    assert historical["rendiconto"]["data"]["knowledgeSha256"]==historical["conoscenza"]["sha256"]

    def predecessor(row):
        data=row["data"]
        fields=("parentSha256",) if row["kind"]=="conoscenza" else ("previousLedgerSha256","parentLedgerSha256")
        declared=next((data[name] for name in fields if name in data),None)
        if declared is not None:
            return declared
        explicit_sources={
            (93,"conoscenza"):("baselineSource",),
            (93,"rendiconto"):("sources","previous"),
            (94,"rendiconto"):("sourcePins","previousLedger"),
        }
        route=explicit_sources.get((row["version"],row["kind"]))
        if route is None:
            return None
        entry=data
        for key in route:
            entry=entry[key]
        pin=entry["sha256"]
        prior=objects[pin]
        assert prior["path"]==entry["path"]
        return pin

    def brief(row):
        return {key:row[key] for key in ("version","group","sha256","gitBlob")}

    links={}
    for kind in ("conoscenza","rendiconto"):
        items=[]
        for n in range(93,271):
            row=record[n,kind]
            pin=predecessor(row)
            target=objects.get(pin)
            if target:
                assert target["kind"]==kind and target["version"]<n,(kind,n)
                state="MATCHED"
            elif pin is None:
                state="NOT_DECLARED"
            else:
                state="UNRESOLVED"
            items.append(dict(version=n,state=state,predecessorPin=pin,
                              predecessor=brief(target) if target else None))
        links[kind]=items

    def trace(kind):
        start=record[270,kind]
        visited=[]
        while True:
            assert start["sha256"] not in visited
            visited.append(start["sha256"])
            pin=predecessor(start)
            if pin not in objects:
                return dict(chain=[brief(objects[value]) for value in visited],
                            terminalPredecessorPin=pin)
            before=objects[pin]
            assert before["kind"]==kind and before["version"]<start["version"]
            start=before

    knowledgeLinks=[]
    for n in range(93,271):
        ledger=record[n,"rendiconto"]["data"]
        pin=ledger.get("knowledgeSha256",ledger.get("knowledgeAddendumSha256"))
        expected=record[n,"conoscenza"]["sha256"]
        value="MATCHED" if pin==expected else ("NOT_DECLARED" if pin is None else "DIFFERENT")
        knowledgeLinks.append(dict(version=n,state=value,ledgerReference=pin,knowledge=expected))
        assert not ledger.get("finalKnowledgeAccepted",False)

    # v106 fixes the immutable old v105 rather than the separate later replacement.
    for kind in ("conoscenza","rendiconto"):
        assert predecessor(record[106,kind])==historical[kind]["sha256"]
        assert predecessor(historical[kind])==record[104,kind]["sha256"]
    last=record[270,"rendiconto"]["data"]
    assert last["coverage"]["scientificClosures"]==0 and not last["completeGithubTransferVerified"]
    traces={kind:trace(kind) for kind in links}
    report=dict(schema="BKL046_HISTORICAL_LEDGER_PROVENANCE_AUDIT_V1",
      auditedHead=contract["ref"],projectTree=contract["projectTree"],
      localEvidenceSha256=digest(raw),mainObjectCount=len(current),historicalObjectCount=len(variants),
      sourceArchiveSha256=contract["existingArchiveSha256"],
      historicalV105={kind:brief(row) for kind,row in historical.items()},
      currentV105={kind:brief(record[105,kind]) for kind in historical},
      linkSummary={kind:dict(Counter(r["state"] for r in rows)) for kind,rows in links.items()},
      crossLinkSummary=dict(Counter(r["state"] for r in knowledgeLinks)),
      links=links,knowledgeLinks=knowledgeLinks,backwardTraces=traces,
      allMilestoneAttachmentsVerified=False,finalKnowledgeVerified=False)
    with output.open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(report,writer,sort_keys=True,allow_nan=False,indent=2)
        writer.write("\n")


if __name__=="__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))