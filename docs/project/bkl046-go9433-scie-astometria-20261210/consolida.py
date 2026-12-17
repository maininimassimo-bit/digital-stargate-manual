"""Reconcile the short-source match proximity for GO9433 extended trails into the BKL-046 evidence ledger."""
from hashlib import sha256
import json
from pathlib import Path
import runpy


HERE=Path(__file__).resolve().parent
PARENT="c03cbba981650b838876cc86288d9c77cc30354c"
ARCHIVE=("BKL046-GO9433-Scie-Riferimento-Breve-20261210.zip",
         "b5fb6d72c2d2deccc0980632487709e77f81301a38a4d934681a84cf974ab8eb")
HELPER_PIN="0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b"


def main():
    helper=HERE.parent/"BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"
    if sha256(helper.read_bytes()).hexdigest()!=HELPER_PIN:
        raise ValueError("Pinned parent verifier differs")
    api=runpy.run_path(str(helper))

    def previous(leaf):
        path=f"docs/project/bkl046-go9433-scie-riferimento-breve-20261210/finali/{leaf}"
        _,raw,provenance=api["fetch"]((PARENT,path,ARCHIVE,leaf))
        return json.loads(raw),provenance

    ledger,l_pin=previous("rendiconto-v467.json")
    knowledge,k_pin=previous("conoscenza-v467.json")
    if (ledger["knowledgeSha256"]!=k_pin["sha256"] or knowledge["scientificClosures"]!=0
            or ledger["scientificClosuresAdded"]!=0 or knowledge["finalKnowledgeAccepted"]
            or ledger["completeGithubTransferVerified"] or len(ledger["axes"])!=25
            or not all(row["open"] for row in ledger["axes"])):
        raise ValueError("Unexpected parent acceptance state")
    raw=(HERE/"riscontro.json").read_bytes()
    if raw!=(HERE/"replica.json").read_bytes():
        raise ValueError("H and physical K measurements differ")
    report=json.loads(raw)
    if (report["schema"]!="BKL046_GO9433_EXTENDED_TRAIL_MATCH_PROXIMITY_V1"
            or report["scientificClosures"] or report["nativeExecutions"]
            or len(report["rows"])!=4 or report["sourcePhysicallyIdentified"]):
        raise ValueError("Measured scope differs")
    evidence={"reportSha256":sha256(raw).hexdigest(),"protocolSha256":report["protocolSha256"],
              "replayFromPhysicalKIdentical":True,"reconcilesWithoutClosing":"SATURATION_BLEND/1",
              "diagnostic":report}
    axis,=[row for row in ledger["axes"] if row["id"]=="SATURATION_BLEND/1"]
    axis["additionalEvidenceV468"]=evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V468",baseVersion=467,
                     parentSha256=k_pin["sha256"],incrementV468=evidence)
    data=api["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V468",previousLedgerSha256=l_pin["sha256"],
                  knowledgeSha256=sha256(data).hexdigest(),reconciliationV468=evidence)
    dest=HERE/"finali"
    dest.mkdir()
    with (dest/"conoscenza-v468.json").open("xb") as file:
        file.write(data)
    with (dest/"rendiconto-v468.json").open("xb") as file:
        file.write(api["encode"](ledger))


if __name__=="__main__":
    main()