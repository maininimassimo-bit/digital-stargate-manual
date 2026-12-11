"""Reconcile the held-out transparency reanalysis into the BKL-046 evidence ledger."""
from hashlib import sha256
import json
from pathlib import Path
import runpy


HERE=Path(__file__).resolve().parent
PARENT="00f20ec68c54896202de6da0ade8e81faea34387"
ARCHIVE=("BKL046-DECam-S12-Flat-Coppie-Disgiunte-20261210.zip",
         "69b32e2a6b0a68f2c17170e86b996d36ce0b83fc872f777648f6da554e6ee0c7")
HELPER_PIN="0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b"


def main():
    helper=HERE.parent/"BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"
    if sha256(helper.read_bytes()).hexdigest()!=HELPER_PIN:
        raise ValueError("Pinned parent verifier differs")
    api=runpy.run_path(str(helper))

    def previous(leaf):
        path=f"docs/project/bkl046-decam-s12-flat-coppie-disgiunte-20261210/finali/{leaf}"
        _,raw,provenance=api["fetch"]((PARENT,path,ARCHIVE,leaf))
        return json.loads(raw),provenance

    ledger,l_pin=previous("rendiconto-v462.json")
    knowledge,k_pin=previous("conoscenza-v462.json")
    if (ledger["knowledgeSha256"]!=k_pin["sha256"] or knowledge["scientificClosures"]!=0
            or ledger["scientificClosuresAdded"]!=0 or knowledge["finalKnowledgeAccepted"]
            or ledger["completeGithubTransferVerified"] or len(ledger["axes"])!=25
            or not all(row["open"] for row in ledger["axes"])):
        raise ValueError("Unexpected parent acceptance state")
    raw=(HERE/"riscontro.json").read_bytes()
    if raw!=(HERE/"replica.json").read_bytes():
        raise ValueError("H and physical K measurements differ")
    report=json.loads(raw)
    if (report["schema"]!="BKL046_DECAM_S12_BLOCK_HELD_OUT_TRANSPARENCY_V1"
            or report["scientificClosure"] or report["nativeExecutions"]
            or set(report["comparisons"])!={"A-before","A-after","B-before","B-after"}):
        raise ValueError("Measured scope differs")
    evidence={"reportSha256":sha256(raw).hexdigest(),"protocolSha256":report["protocolSha256"],
              "replayFromPhysicalKIdentical":True,"reconcilesWithoutClosing":"DIFFUSE_BACKGROUND/2",
              "diagnostic":report}
    axis,=[row for row in ledger["axes"] if row["id"]=="DIFFUSE_BACKGROUND/2"]
    axis["additionalEvidenceV463"]=evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V463",baseVersion=462,
                     parentSha256=k_pin["sha256"],incrementV463=evidence)
    data=api["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V463",previousLedgerSha256=l_pin["sha256"],
                  knowledgeSha256=sha256(data).hexdigest(),reconciliationV463=evidence)
    dest=HERE/"finali"
    dest.mkdir()
    with (dest/"conoscenza-v463.json").open("xb") as file:
        file.write(data)
    with (dest/"rendiconto-v463.json").open("xb") as file:
        file.write(api["encode"](ledger))


if __name__=="__main__":
    main()