from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
from subprocess import check_output
from zipfile import ZipFile, ZIP_DEFLATED

base=Path(__file__).resolve().parent
repo="maininimassimo-bit/digital-stargate-manual"
owner_matrix=Path(r"O:\BKL046-criteri-matrice-v3\BKL-046-MATRICE-CRITERI-v3.json")
sources={
 "axisLedger":("3cfe4ce2c86757fb05c3d67494ab05a0d30346c1","bkl046-residual-evidence-v91/rendiconto.json"),
 "previousLedger":("439cdba7d5e5b1949b22e2fc3c277a471254696a","bkl046-residual-evidence-v93/rendiconto-v93.json"),
 "previousKnowledge":("439cdba7d5e5b1949b22e2fc3c277a471254696a","bkl046-residual-evidence-v93/conoscenza-v93.json"),
 "ngcInjection":("3d9e41e66a0860c667df63a22c83bdfb914b0d16","bkl046-ngc2808-uvis-f814w-injection-mask-flux-v1/sintesi.json"),
 "ngcBlind":("6abca10a4d8c2c7d626708ab3e9886225fe041c9","bkl046-ngc2808-uvis-f814w-blind-aperture-v1/sintesi.json"),
 "ngcMasks":("d3004d87c672fdbfd237fb3a89b34be0fb9f913e","bkl046-ngc2808-uvis-f814w-blind-readmission-v1/sintesi.json"),
 "omegaMasks":("a3ddaf808774b0e7d0dced38fd6ca84baa0a4316","bkl046-omega-uvis-f814w-blind-readmission-v1/sintesi.json"),
 "maskReconstruction":("a42bb2a75e29ef4c6a4e0c47a6d3f4e4bb6f63d9","bkl046-detector-mask-reconstruction-v1/manifest.json"),
 "m8Edge":("55ffeefd779be226579b8a8bd768999d0fa189ec","bkl046-m8-m20-diffuse-edge-location-v1/sintesi.json"),
 "icEdge":("2f9b51d64b2e8e393e8043d115ecedc59f3af11e","bkl046-ic1805-diffuse-edge-location-v1/sintesi.json"),
 "icTemporal":("df97edd6acb34c1c4359cd8d5f42cb15d43d1cc3","bkl046-ic1805-temporal-background-v1/sintesi.json"),
 "m8Temporal":("e685d4dce1d7a7b4a7d2dd64a3311a90a0fc6656","bkl046-m8-m20-temporal-background-v1/sintesi.json"),
}

def sha(raw):
    return sha256(raw).hexdigest()

def encode(value):
    return (json.dumps(value,indent=2,sort_keys=True,ensure_ascii=False)+"\n").encode()

def preserve(path,raw):
    if not path.exists():
        with path.open("xb") as handle:
            handle.write(raw)
    assert path.read_bytes()==raw,path

def fetch(commit,path):
    results=json.loads(check_output(["gh","api",f"repos/{repo}/contents/docs/project/{path}?ref={commit}"]))
    if results.get("encoding")!="base64":
        results=json.loads(check_output(["gh","api",f"repos/{repo}/git/blobs/{results['sha']}"]))
    return b64decode(results["content"])

def main():
    evidence={key:fetch(*location) for key,location in sources.items()}
    docs={key:json.loads(raw) for key,raw in evidence.items()}
    ledger=docs["axisLedger"]
    coverage=ledger["coverage"]
    assert coverage==docs["previousLedger"]["coverage"]==dict(requirements=4920,criteria=14521,
        ownerCriteriaOpen=19,scientificAxesOpen=25,scientificClosures=0,scientificFamiliesOpen=7)
    axes={row["id"]:row for row in ledger["axes"]}
    assert len(axes)==25 and all(row["open"] for row in axes.values())
    assert len({name.split("/")[0] for name in axes})==7
    matrix=owner_matrix.read_bytes()
    assert sha(matrix)=="cea3e97fdff8e3518e72d98d1b714e01581185b75b03faece9c2d1efb513c7bf"
    criteria=json.loads(matrix)["criteria"]
    assert len(criteria)==19 and {row["id"] for row in criteria}=={row["id"] for row in ledger["ownerCriteria"]}
    assert all(row["status"]=="NOT_YET_SATISFIED" for row in criteria)
    partial_evidence={
       "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_02":["ngcMasks","omegaMasks","m8Edge","icEdge","icTemporal","m8Temporal"],
       "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_03":["ngcBlind","m8Edge","icEdge"],
       "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_05":["ngcInjection","ngcMasks","omegaMasks","icEdge","m8Temporal"],
       "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_06":["maskReconstruction"],
       "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_02":["maskReconstruction"],
       "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_04":["maskReconstruction"],
       "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_05":["maskReconstruction"],
       "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_07":["maskReconstruction"],
    }
    owner=[dict(id=row["id"],status=row["status"],remaining=row["remaining"],
                responsibility=row["nextVerification"]["responsibility"],addedEvidence=partial_evidence.get(row["id"],[]))
           for row in criteria]
    assert all(doc["scientificClosures"]==0 for key,doc in docs.items() if key not in ("axisLedger","previousLedger"))
    ngc=docs["ngcMasks"]["summary"]
    omega=docs["omegaMasks"]["summary"]
    for cohort,assertions in ((ngc,((35,3),(43,42),(42,40))),(omega,((19,10),(21,37),(19,35)))):
        for name,(positive,transient) in zip(("recomputed","nearest","four"),assertions,strict=True):
            row=cohort[name]
            assert row["persistentPairsWithinFivePct"]==positive and row["transientPositiveMeasured"]==transient
    assert docs["ngcInjection"]["flux"]["nearest"]["persistentPairsWithinFivePct"]==48
    assert docs["ngcBlind"]["summary"]["recomputed"]["persistentPairsWithinFivePct"]==35
    assert len(docs["m8Edge"]["jointPassButSignalLost"])==6 and len(docs["icEdge"]["jointPassButSignalLost"])==61
    assert docs["icTemporal"]["summary"]["forecastJointPass"]==4 and docs["m8Temporal"]["summary"]["forecastJointPass"]==1
    published=docs["maskReconstruction"]
    assert published["completeCorpusTransferVerified"] is False
    assert len(published["fields"])==2
    local=Path(r"O:\BKL046-GitHub-ricostruzione-maschere-v1\copia-da-GitHub\maschere\riscontro.json").read_bytes()
    remote_restore=json.loads(local)
    assert remote_restore["remoteSourcesOnly"] and remote_restore["commit"]==sources["maskReconstruction"][0]
    assert remote_restore["manifestSha256"]==sha(evidence["maskReconstruction"])
    for field,row in remote_restore["fields"].items():
        expected=published["fields"][field]
        assert row["masks"]==8 and row["outputs"]==expected["outputs"]
    p=(base/"prerequisiti-locali.json").read_bytes()
    native=json.loads(p)
    assert native["subjectSha256"]==docs["previousLedger"]["stream34"]["subjectSha256"]
    assert native["approvalLanesInspected"]==dict(adjacentFiles=[],authenticatedApprovalsVerified=False)
    assert native["nativeExecutions"]==0 and native["admissionRequested"] is False
    native_state=dict(subjectSha256=native["subjectSha256"],checkpointSha256=sha(p),admissionRequested=False,
                      approvalsVerified=False,checks={name:entry["status"] for name,entry in native["checks"].items()})
    scope=[
      dict(axis=name,open=True,criterion=axes[name]["closureCriterion"],evidence=items)
      for name,items in (
        ("SATURATION_BLEND/1",["ngcInjection","ngcBlind","ngcMasks","omegaMasks"]),
        ("SATURATION_BLEND/4",["ngcMasks","omegaMasks","maskReconstruction"]),
        ("DIFFUSE_BACKGROUND/1",["m8Edge","icEdge","icTemporal","m8Temporal"]),
        ("DIFFUSE_BACKGROUND/2",["icTemporal","m8Temporal"]),
        ("DIFFUSE_BACKGROUND/3",["m8Edge","icEdge","icTemporal","m8Temporal"]))]
    knowledge=dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V94",baseVersion=ledger["baselineKnowledge"],
        parentSha256=sha(evidence["previousKnowledge"]),maskReadmission=dict(ngc2808=ngc,omega=omega,
            decision="Keep the original experimental readmission rules out of production because of greater transient leakage in both fields."),
        diffuse=dict(m8EdgeJointPassWithSignalLoss=6,icEdgeJointPassWithSignalLoss=61,
                    m8Interpolation=docs["m8Temporal"]["summary"],icInterpolation=docs["icTemporal"]["summary"],
                    decision="Treat residual improvement and calibrated signal preservation as distinct endpoints."),
        recovery=dict(reconstructedMasks=16,receiptSha256=sha(local),scope="Experimental FITS masks and exact remote inputs"),
        finalKnowledgeAccepted=False,scientificClosures=0)
    knowledge_bytes=encode(knowledge)
    delta=dict(schema="BKL046_RESIDUAL_EVIDENCE_V94_ADDENDUM",coverage=coverage,axisUpdates=scope,
        ownerCriteria=owner,native=native_state,openAxes=sorted(axes),matrixSha256=sha(matrix),
        sourcePins={key:dict(commit=commit,path="docs/project/"+path,sha256=sha(evidence[key]))
                    for key,(commit,path) in sources.items()},knowledgeSha256=sha(knowledge_bytes),
        finalKnowledgeAccepted=False,completeGithubTransferVerified=False,scientificClosuresAdded=0)
    preserve(base/"conoscenza-v94.json",knowledge_bytes)
    preserve(base/"rendiconto-v94.json",encode(delta))
    members={name:(base/name).read_bytes() for name in (
        "README.md","consolida-v94.py","conoscenza-v94.json","rendiconto-v94.json","prerequisiti-locali.json")}
    members.update({f"fonti/{key}.json":raw for key,raw in evidence.items()})
    members.update({"fonti/ricostruzione-locale.json":local,"fonti/matrice-locale.json":matrix})
    archive=base/"BKL046-rendiconto-v94.zip"
    if not archive.exists():
        with ZipFile(archive,"x",ZIP_DEFLATED) as target:
            for name,raw in members.items():
                target.writestr(name,raw)
    raw=archive.read_bytes()
    storage=Path(r"U:\coordinatore-r4-bkl046\DSG-Shared-BKL046-rendiconto-v94")
    storage.mkdir(exist_ok=True)
    preserve(storage/archive.name,raw)
    for copy in (archive,storage/archive.name):
        with ZipFile(copy) as package:
            assert package.namelist()==list(members)
            assert all(package.read(name)==value for name,value in members.items())
    receipt=encode(dict(archive=archive.name,copies=2,sha256=sha(raw),members={name:sha(value) for name,value in members.items()}))
    for folder in (base,storage):
        preserve(folder/"custodia.json",receipt)
    print(sha(raw))

if __name__=="__main__":
    main()
