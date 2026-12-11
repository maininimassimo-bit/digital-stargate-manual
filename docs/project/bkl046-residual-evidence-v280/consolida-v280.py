"""Bind raw ZTF noise and candidate native review criteria to BKL-046 v279."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys

INDEX="49ca845df17df7ad7d1a1a9368708b75990bdd455d96a689c19ebe2b7e5c3423"
BRIGHT="20180622292558"
CONTROLS=("20180619292442","20180708267083","20180709251007")
CCDS=(8,12,14,15)
AXES=("horizontal","vertical")
COVERAGE=dict(criteria=14521,ownerCriteriaOpen=19,requirements=4920,
              scientificAxesOpen=25,scientificClosures=0,scientificFamiliesOpen=7)
FINDINGS=("ztfNoiseMaskSelection","marsCandidateEvidenceReview")
CRITERIA={
    "DIFFUSE_BACKGROUND/2":FINDINGS,
    "NOISE_FLUX/1":FINDINGS,
    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_04":FINDINGS,
    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_05":FINDINGS,
    "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_03":FINDINGS,
}


def digest(raw):
    return sha256(raw).hexdigest()


def need(condition,message):
    if not condition:
        raise ValueError(message)


def read(path,sha):
    raw=path.read_bytes()
    need(digest(raw)==sha,f"Pinned input changed: {path.name}")
    return json.loads(raw)


def encode(value):
    return (json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()


def interval(values):
    return [min(values),max(values)]


def parent_valid(ledger,knowledge,sources):
    need(ledger["coverage"]==COVERAGE and len(ledger["axes"])==25
         and all(row["open"] for row in ledger["axes"])
         and len({row["id"].partition("/")[0] for row in ledger["axes"]})==7
         and len(ledger["ownerCriteria"])==19
         and all(row["status"]=="NOT_YET_SATISFIED" for row in ledger["ownerCriteria"])
         and ledger["knowledgeSha256"]==sources["conoscenza-v279.json"]["sha256"]
         and not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"]
         and not knowledge["finalKnowledgeAccepted"] and knowledge["scientificClosures"]==0,
         "Parent coverage or delivery status differs")


def noise(evidence,sources):
    baseline,paired,split,extra=(evidence[name] for name in
        ("rumore-overscan.json","rumore-dq.json","rumore-bit.json","rumore-notti.json"))
    need(all(row["scientificClosures"]==row["nativeExecutions"]==0 for row in (baseline,paired,split,extra)),
         "Offline noise evidence promoted")
    need(len(baseline["observations"])==16 and len(baseline["comparisons"])==12
         and paired["bright"]==split["bright"]==extra["bright"]==BRIGHT
         and paired["quiet"]==split["quiet"]==CONTROLS[-1]
         and split["parentPins"]["riscontro-v2.json"]==sources["rumore-dq.json"]["sha256"]
         and split["sourceBitNumbers"]==[1,11]
         and extra["controlNights"]==list(CONTROLS[:2]) and extra["usesSameBrightExposure"] is True,
         "Noise evidence denominator or lineage differs")
    expected={(c,r) for c in CCDS for r in CONTROLS[:2]}
    need(len(extra["comparisons"])==len(expected)
         and {(r["ccd"],r["control"]) for r in extra["comparisons"]}==expected
         and all(row["qualified"] for row in extra["comparisons"]),
         "Additional night coverage changed")
    need([row["ccd"] for row in paired["results"]]==[row["ccd"] for row in split["results"]]==list(CCDS),
         "July 9 CCD roster differs")
    groups={ref:[r for r in extra["comparisons"] if r["control"]==ref] for ref in CONTROLS[:2]}
    groups[CONTROLS[-1]]=split["results"]
    by_night={}
    for ref,rows in groups.items():
        profiles=[r["orientation"][axis] for r in rows for axis in AXES]
        need(all(p["cells"]==r["pairedSkyCells"] for r in rows for p in r["orientation"].values()),
             "Compared masks do not have common cellular support")
        by_night[ref]=dict(cellsAcrossFourCcd=sum(r["pairedSkyCells"] for r in rows),
            sourceBitsRemovalMedianReductionDn2=interval([p["sourceBitsReductionWithOtherBitsRetainedDn2"][1] for p in profiles]),
            otherBitsRemovalAbsoluteMedianChangeDn2Max=max(abs(p["otherBitsReductionWithSourceBitsRetainedDn2"][1]) for p in profiles),
            dqZeroToNominalShotMedianRatio=interval([p["passes"]["dqZero"]["ratioToNominalShotP10P50P90"][1] for p in profiles]))
    need([by_night[ref]["cellsAcrossFourCcd"] for ref in CONTROLS]==[429,472,473],"Sky-cell counts differ")
    return dict(sources=[sources[n] for n in ("rumore-overscan.json","rumore-dq.json","rumore-bit.json","rumore-notti.json")],
                sourceBitNumbers=[1,11],brightExposure=BRIGHT,byControl=by_night,
                boundary="Le tre notti di controllo condividono la stessa posa brillante. Le selezioni usano celle appaiate. "
                         "Il confronto non identifica la causa fisica del residuo né misura il guadagno indipendentemente.")


def review(evidence,sources):
    proposed= evidence["criteri-candidati.json"]
    fixture=evidence["criteri-fixture.json"]
    need(proposed["thresholdsApproved"] is False and proposed["rawZtfAdmissibleForM20NativeReason"] is False
         and proposed["nativeAdmission"] is False and proposed["scientificClosures"]==0
         and fixture["approvedThresholds"] is False and fixture["simulatedEvidence"] is True
         and fixture["nativeExecutions"]==fixture["scientificClosures"]==0
         and len(fixture["cases"])==19
         and proposed["independentEndpoints"]==["photometry3px","photometry7px","psf","background"],
         "Review draft scope changed")
    return dict(sources=[sources[n] for n in ("criteri-candidati.json","criteri-fixture.json")],
                simulatedCases=len(fixture["cases"]),endpointNames=proposed["independentEndpoints"],
                exactPjsrCandidateSha256=proposed["sourcePins"]["pjsrCandidate"],
                remaining=["Qualifica SCM elevata sulla VM e revisione del launcher esatto.",
                           "Approvazione delle soglie native e ammissione R4.",
                           "Evidenze Orion e M20 attribuite al processo originale e rilascio verificato."],
                acceptedThresholds=False,nativeExecutions=0)


def main(root,output):
    sources=read(root/"fonti.json",INDEX)
    evidence={name:read(root/"fonti"/name,meta["sha256"]) for name,meta in sources.items()}
    old=evidence["rendiconto-v279.json"]
    parent=evidence["conoscenza-v279.json"]
    parent_valid(old,parent,sources)
    ledger=deepcopy(old)
    findings=dict(zip(FINDINGS,(noise(evidence,sources),review(evidence,sources)),strict=True))
    visited=set()
    for rows in (ledger["axes"],ledger["ownerCriteria"]):
        for row in rows:
            if row["id"] in CRITERIA:
                visited.add(row["id"])
                row["additionalEvidenceV280"]={"references":CRITERIA[row["id"]],"statusChanged":False}
    need(visited==set(CRITERIA),"A required criterion link is missing")
    knowledge=dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V280",baseVersion=parent["baseVersion"],
                   parentSha256=sources["conoscenza-v279.json"]["sha256"],
                   delivery=parent["delivery"],additions=findings,finalKnowledgeAccepted=False,
                   scientificClosures=0)
    body=encode(knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V280",previousLedgerSha256=sources["rendiconto-v279.json"]["sha256"],
                  knowledgeSha256=digest(body),scientificClosuresAdded=0,
                  reconciliationV280=dict(sourceIndexSha256=INDEX,sources=sources,findings=findings,
                                           criteriaSupplemented=sorted(visited)))
    output.mkdir()
    with (output/"conoscenza-v280.json").open("xb") as writer:
        writer.write(body)
    with (output/"rendiconto-v280.json").open("xb") as writer:
        writer.write(encode(ledger))


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))
