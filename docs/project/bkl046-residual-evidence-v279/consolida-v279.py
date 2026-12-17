"""Bind the two raw ZTF measurements to the unchanged BKL-046 closure criteria."""
from hashlib import sha256
import json
from pathlib import Path
import sys

INDEX = "9fc9ad71cdc96d1a9d5577f47a0f29e27c0a964b1ab2001684d1cbc125706908"
EXPOSURES = ("20180619292442","20180622292558","20180708267083","20180709251007")
CCDS = (8,12,14,15)
COVERAGE = dict(criteria=14521,ownerCriteriaOpen=19,requirements=4920,
                scientificAxesOpen=25,scientificClosures=0,scientificFamiliesOpen=7)
FINDING = "ztfRawSkyAndElectronicPedestal"
OWNER = ("OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_04",
         "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_05",
         "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_03")


def digest(raw):
    return sha256(raw).hexdigest()


def need(condition,message):
    if not condition:
        raise ValueError(message)


def read(path, expected):
    raw = path.read_bytes()
    need(digest(raw)==expected,f"Source differs: {path.name}")
    return json.loads(raw)


def encode(value):
    return (json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()


def interval(sequence):
    return [min(sequence),max(sequence)]


def validate_parent(ledger,knowledge,sources):
    need(ledger["coverage"]==COVERAGE and len(ledger["axes"])==25
         and all(row["open"] for row in ledger["axes"])
         and len({row["id"].partition("/")[0] for row in ledger["axes"]})==7
         and len(ledger["ownerCriteria"])==19
         and all(row["status"]=="NOT_YET_SATISFIED" for row in ledger["ownerCriteria"])
         and ledger["knowledgeSha256"]==sources["conoscenza-v278.json"]["sha256"]
         and not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"]
         and not knowledge["finalKnowledgeAccepted"] and knowledge["scientificClosures"]==0,
         "Parent criteria or delivery state differs")


def derive(evidence,sources):
    single = evidence["singolo-riscontro.json"]
    controls = evidence["controlli-riscontro.json"]
    single_raw = evidence["singolo-input.json"]["raw"]
    all_raw = evidence["controlli-input.json"]["raw"]
    need(single["scientificClosures"]==controls["scientificClosures"]==controls["nativeExecutions"]==0
         and single["pixInsightStarted"] is False
         and single["inputsSha256"]==sources["singolo-input.json"]["sha256"]
         and controls["inputsSha256"]==sources["controlli-input.json"]["sha256"],
         "Offline scope or input manifest differs")
    need([row["ref"] for row in single_raw]==list(EXPOSURES) and
         [(row["ref"],row["ccd"]) for row in all_raw]==
         [(ref,ccd) for ref in EXPOSURES for ccd in CCDS], "Exposure roster differs")
    for anchor in single_raw:
        peers = [row for row in all_raw if row["ref"]==anchor["ref"]]
        need(len(peers)==4 and peers[0]["sha256"]==anchor["sha256"]
             and all(abs(peer["obsjd"]-anchor["obsjd"])<1e-8 for peer in peers),
             "Contemporaneous exposure binding differs")
    pairs = single["independentlySlotMatched"]
    comparisons = controls["comparisons"]
    other = (EXPOSURES[0],EXPOSURES[2],EXPOSURES[3])
    need([row["control"] for row in pairs]==list(other) and
         all(row["bright"]==EXPOSURES[1] and row["commonCells"]==59 for row in pairs),
         "Single-CCD WCS support differs")
    need([(row["ccd"],row["control"]) for row in comparisons]==
         [(ccd,ref) for ccd in CCDS for ref in other] and
         all(row["bright"]==EXPOSURES[1] and row["detectorTiles"]==121 for row in comparisons),
         "Multi-CCD detector support differs")
    pairs = [row["contrastsP10P50P90Dn"][1] for row in pairs if row["control"] in EXPOSURES[2:]]
    july = [row for row in comparisons if row["ccd"]!=8 and row["control"] in EXPOSURES[2:]]
    return dict(
        sources=[sources[name] for name in ("singolo-input.json","singolo-riscontro.json",
                                           "controlli-input.json","controlli-riscontro.json")],
        rawFiles=16, matchedSkyCells=59, detectorTilesPerQuadrant=121,
        m20JulyMedianContrastDn={name:interval([row[name] for row in pairs]) for name in sorted(pairs[0])},
        controlJulyRawMedianContrastDn=interval([row["rawTileContrastP10P50P90Dn"][1] for row in july]),
        controlJulyOverscanCorrectedMedianContrastDn=interval(
            [row["correctedTileContrastP10P50P90Dn"][1] for row in july]),
        controlJulyMaximumOverscanStageChangeDn=max(
            abs(row["correctedTileContrastP10P50P90Dn"][1]-row["rawTileContrastP10P50P90Dn"][1]) for row in july),
        boundary="Stesse esposizioni, due confronti: celle di cielo nel CCD08 e celle di rivelatore nei controlli. "
                 "La sorgente fisica del rialzo e la riproduzione nativa PixInsight/MARS restano da verificare.",
    )


def main(folder,output):
    sources = read(folder/"fonti.json",INDEX)
    evidence = {name:read(folder/"fonti"/name,meta["sha256"]) for name,meta in sources.items()}
    ledger = evidence["rendiconto-v278.json"]
    parent = evidence["conoscenza-v278.json"]
    validate_parent(ledger,parent,sources)
    finding = derive(evidence,sources)
    axis = "DIFFUSE_BACKGROUND/2"
    evidence_link = dict(references=[FINDING],statusChanged=False)
    for rows,keys in ((ledger["axes"],(axis,)),(ledger["ownerCriteria"],OWNER)):
        need(set(keys)<={row["id"] for row in rows},"Missing criterion")
        for row in rows:
            if row["id"] in keys:
                need("additionalEvidenceV279" not in row,"Duplicate evidence")
                row["additionalEvidenceV279"] = evidence_link
    findings = {FINDING:finding}
    knowledge = dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V279",baseVersion=parent["baseVersion"],
                     parentSha256=sources["conoscenza-v278.json"]["sha256"],
                     delivery=parent["delivery"],additions=findings,finalKnowledgeAccepted=False,
                     scientificClosures=0)
    body = encode(knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V279",previousLedgerSha256=sources["rendiconto-v278.json"]["sha256"],
                  knowledgeSha256=digest(body),scientificClosuresAdded=0,
                  reconciliationV279=dict(sourceIndexSha256=INDEX,sources=sources,findings=findings,
                                           axesSupplemented=[axis],ownerCriteriaSupplemented=sorted(OWNER)))
    output.mkdir()
    with (output/"conoscenza-v279.json").open("xb") as writer:
        writer.write(body)
    with (output/"rendiconto-v279.json").open("xb") as writer:
        writer.write(encode(ledger))


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))
