"""Reconcile the nested detector-block omission control into the BKL-046 evidence ledger."""
from hashlib import sha256
import json
from pathlib import Path
import runpy


HERE=Path(__file__).resolve().parent
PARENT="f7826f27b7b148bd935ad05780b1c76ca463e350"
ARCHIVE=("BKL046-DECam-S12-Trasparenza-Fuori-Blocco-20261210.zip",
         "d2d4a3b882721ac5ac844b1d389e9eb8b76511e24a8df3ac727e574de3b0131f")
HELPER_PIN="0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b"


def main():
    helper=HERE.parent/"BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"
    if sha256(helper.read_bytes()).hexdigest()!=HELPER_PIN:
        raise ValueError("Pinned parent verifier differs")
    api=runpy.run_path(str(helper))

    def previous(leaf):
        path=f"docs/project/bkl046-decam-s12-trasparenza-fuori-blocco-20261210/finali/{leaf}"
        _,raw,provenance=api["fetch"]((PARENT,path,ARCHIVE,leaf))
        return json.loads(raw),provenance

    ledger,l_pin=previous("rendiconto-v463.json")
    knowledge,k_pin=previous("conoscenza-v463.json")
    if (ledger["knowledgeSha256"]!=k_pin["sha256"] or knowledge["scientificClosures"]!=0
            or ledger["scientificClosuresAdded"]!=0 or knowledge["finalKnowledgeAccepted"]
            or ledger["completeGithubTransferVerified"] or len(ledger["axes"])!=25
            or not all(row["open"] for row in ledger["axes"])):
        raise ValueError("Unexpected parent acceptance state")
    raw=(HERE/"riscontro.json").read_bytes()
    if raw!=(HERE/"replica.json").read_bytes():
        raise ValueError("H and physical K measurements differ")
    report=json.loads(raw)
    if (report["schema"]!="BKL046_DECAM_S12_HELD_OUT_TRANSPARENCY_OMISSION_V1"
            or report["scientificClosure"] or report["nativeExecutions"]
            or set(report["comparisons"])!={"A-before","A-after","B-before","B-after"}):
        raise ValueError("Measured scope differs")
    evidence={"reportSha256":sha256(raw).hexdigest(),"protocolSha256":report["protocolSha256"],
              "replayFromPhysicalKIdentical":True,"reconcilesWithoutClosing":"DIFFUSE_BACKGROUND/2",
              "diagnostic":report}
    axis,=[row for row in ledger["axes"] if row["id"]=="DIFFUSE_BACKGROUND/2"]
    axis["additionalEvidenceV464"]=evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V464",baseVersion=463,
                     parentSha256=k_pin["sha256"],incrementV464=evidence)
    data=api["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V464",previousLedgerSha256=l_pin["sha256"],
                  knowledgeSha256=sha256(data).hexdigest(),reconciliationV464=evidence)
    dest=HERE/"finali"
    dest.mkdir()
    with (dest/"conoscenza-v464.json").open("xb") as file:
        file.write(data)
    with (dest/"rendiconto-v464.json").open("xb") as file:
        file.write(api["encode"](ledger))


if __name__=="__main__":
    main()