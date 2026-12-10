"""Reconcile the background sensitivity of GO9433 saturated-trail recorded counts into the BKL-046 evidence ledger."""
from hashlib import sha256
import json
from pathlib import Path
import runpy


HERE=Path(__file__).resolve().parent
PARENT="d8badcaf17d53a95becd00c8c49914603e2f1540"
ARCHIVE=("BKL046-N11B-ACS-Kernel-Fondo-20261210.zip",
         "aa3be3bbc6e194cc2c2593e99a7be9aad449876b1b4d39c88403df7eb0ad47f2")
HELPER_PIN="0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b"


def main():
    helper=HERE.parent/"BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"
    if sha256(helper.read_bytes()).hexdigest()!=HELPER_PIN:
        raise ValueError("Pinned parent verifier differs")
    api=runpy.run_path(str(helper))

    def previous(leaf):
        path=f"docs/project/bkl046-n11b-acs-kernel-fondo-20261210/finali/{leaf}"
        _,raw,provenance=api["fetch"]((PARENT,path,ARCHIVE,leaf))
        return json.loads(raw),provenance

    ledger,l_pin=previous("rendiconto-v465.json")
    knowledge,k_pin=previous("conoscenza-v465.json")
    if (ledger["knowledgeSha256"]!=k_pin["sha256"] or knowledge["scientificClosures"]!=0
            or ledger["scientificClosuresAdded"]!=0 or knowledge["finalKnowledgeAccepted"]
            or ledger["completeGithubTransferVerified"] or len(ledger["axes"])!=25
            or not all(row["open"] for row in ledger["axes"])):
        raise ValueError("Unexpected parent acceptance state")
    raw=(HERE/"riscontro.json").read_bytes()
    if raw!=(HERE/"replica.json").read_bytes():
        raise ValueError("H and physical K measurements differ")
    report=json.loads(raw)
    if (report["schema"]!="BKL046_GO9433_EXTENDED_TRAIL_BILATERAL_BACKGROUND_V1"
            or report["scientificClosures"] or report["nativeExecutions"]
            or len(report["observations"])!=4 or report["scientificFluxInferred"]):
        raise ValueError("Measured scope differs")
    evidence={"reportSha256":sha256(raw).hexdigest(),"protocolSha256":report["protocolSha256"],
              "replayFromPhysicalKIdentical":True,"reconcilesWithoutClosing":"SATURATION_BLEND/1",
              "diagnostic":report}
    axis,=[row for row in ledger["axes"] if row["id"]=="SATURATION_BLEND/1"]
    axis["additionalEvidenceV466"]=evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V466",baseVersion=465,
                     parentSha256=k_pin["sha256"],incrementV466=evidence)
    data=api["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V466",previousLedgerSha256=l_pin["sha256"],
                  knowledgeSha256=sha256(data).hexdigest(),reconciliationV466=evidence)
    dest=HERE/"finali"
    dest.mkdir()
    with (dest/"conoscenza-v466.json").open("xb") as file:
        file.write(data)
    with (dest/"rendiconto-v466.json").open("xb") as file:
        file.write(api["encode"](ledger))


if __name__=="__main__":
    main()