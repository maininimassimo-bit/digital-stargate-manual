"""Reconcile the background sensitivity of the N11B held-out kernel into the BKL-046 evidence ledger."""
from hashlib import sha256
import json
from pathlib import Path
import runpy


HERE=Path(__file__).resolve().parent
PARENT="c6b8b1dfa2bc67470a8f03398dc04a978148264d"
ARCHIVE=("BKL046-DECam-S12-Trasparenza-Sensibilita-20261210.zip",
         "673b210bd54633f1b1e241b81cb9c66058e34d8b716f847a5691fbb05e4a14a7")
HELPER_PIN="0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b"


def main():
    helper=HERE.parent/"BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"
    if sha256(helper.read_bytes()).hexdigest()!=HELPER_PIN:
        raise ValueError("Pinned parent verifier differs")
    api=runpy.run_path(str(helper))

    def previous(leaf):
        path=f"docs/project/bkl046-decam-s12-trasparenza-sensibilita-20261210/finali/{leaf}"
        _,raw,provenance=api["fetch"]((PARENT,path,ARCHIVE,leaf))
        return json.loads(raw),provenance

    ledger,l_pin=previous("rendiconto-v464.json")
    knowledge,k_pin=previous("conoscenza-v464.json")
    if (ledger["knowledgeSha256"]!=k_pin["sha256"] or knowledge["scientificClosures"]!=0
            or ledger["scientificClosuresAdded"]!=0 or knowledge["finalKnowledgeAccepted"]
            or ledger["completeGithubTransferVerified"] or len(ledger["axes"])!=25
            or not all(row["open"] for row in ledger["axes"])):
        raise ValueError("Unexpected parent acceptance state")
    raw=(HERE/"riscontro.json").read_bytes()
    if raw!=(HERE/"replica.json").read_bytes():
        raise ValueError("H and physical K measurements differ")
    report=json.loads(raw)
    if (report["schema"]!="BKL046_N11B_ACS_PSF_BACKGROUND_ANNULI_V1"
            or report["scientificClosure"] or report["nativeExecutions"]
            or len(report["rows"])!=12 or report["independentNewStars"]!=0):
        raise ValueError("Measured scope differs")
    evidence={"reportSha256":sha256(raw).hexdigest(),"protocolSha256":report["protocolSha256"],
              "replayFromPhysicalKIdentical":True,"reconcilesWithoutClosing":"FILTER_COLOR/3",
              "diagnostic":report}
    axis,=[row for row in ledger["axes"] if row["id"]=="FILTER_COLOR/3"]
    axis["additionalEvidenceV465"]=evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V465",baseVersion=464,
                     parentSha256=k_pin["sha256"],incrementV465=evidence)
    data=api["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V465",previousLedgerSha256=l_pin["sha256"],
                  knowledgeSha256=sha256(data).hexdigest(),reconciliationV465=evidence)
    dest=HERE/"finali"
    dest.mkdir()
    with (dest/"conoscenza-v465.json").open("xb") as file:
        file.write(data)
    with (dest/"rendiconto-v465.json").open("xb") as file:
        file.write(api["encode"](ledger))


if __name__=="__main__":
    main()