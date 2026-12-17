from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
from subprocess import check_output
from zipfile import ZipFile, ZIP_DEFLATED

base = Path(__file__).resolve().parent
repo = "maininimassimo-bit/digital-stargate-manual"
v91 = "3cfe4ce2c86757fb05c3d67494ab05a0d30346c1"
sources = {
    "ledger": (v91, "bkl046-residual-evidence-v91/rendiconto.json", None),
    "knowledge": (v91, "bkl046-residual-evidence-v91/conoscenza.json", None),
    "previous": ("8d62ed09a1c0ba310924cd879d6af79c884f07a7", "bkl046-residual-evidence-v92/rendiconto-v92.json", "BKL046-rendiconto-v92-preparazione"),
    "ngcControls": ("af7edbedc4a451a31301c44925eaed1d23819db6", "bkl046-ngc2808-uvis-f814w-peer-veto-controls-v1/sintesi.json", "BKL046-NGC2808-veto-gemella-controlli-v1"),
    "omegaControls": ("df031e941b8f453978c2a31feb6aaafcf6dbcc5b", "bkl046-omega-uvis-f814w-peer-veto-controls-v1/sintesi.json", "BKL046-Omega-veto-gemella-controlli-v1"),
    "localVeto": ("1ccba7cd5eec106ce7acc4b2f0464db2b8152271", "bkl046-omega-uvis-f814w-local-excess-veto-v1/sintesi.json", "BKL046-Omega-veto-eccesso-locale-v1"),
    "injections": ("c7d864adcaa025e10f8c709d7fb72b290c319c30", "bkl046-omega-uvis-f814w-veto-injection-v1/sintesi.json", "BKL046-Omega-veto-iniezioni-v1"),
    "drizzle": ("3f3690f78928fb02b8fc6af0b719b05f8973c2fa", "bkl046-omega-uvis-f814w-injection-mask-replay-v1/sintesi.json", "BKL046-Omega-veto-iniezioni-drizzle-v1"),
    "differentialFlux": ("37f48ca193630cb3cc159034473b4b0dea1274fa", "bkl046-omega-uvis-f814w-injected-flux-v1/sintesi.json", "BKL046-Omega-flusso-iniettato-v1"),
    "supportBound": ("6e57d264afb41e03eac0d778565f1588b9c2f3ca", "bkl046-omega-uvis-f814w-support-bound-v1/sintesi.json", "BKL046-Omega-limite-supporto-v1"),
}

def sha(raw):
    return sha256(raw).hexdigest()

def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode()

def preserve(path, raw):
    if not path.exists():
        with path.open("xb") as handle:
            handle.write(raw)
    assert path.read_bytes() == raw, path

def fetch(commit, path):
    endpoint = f"repos/{repo}/contents/docs/project/{path}?ref={commit}"
    data = json.loads(check_output(["gh", "api", endpoint]))
    assert data["encoding"] == "base64"
    return b64decode(data["content"])

def main():
    remote = {key: fetch(commit, path) for key, (commit, path, _) in sources.items()}
    for key, (_, path, folder) in sources.items():
        if folder:
            local = Path("O:/") / folder / Path(path).name
            assert remote[key] == local.read_bytes(), key
    docs = {key: json.loads(raw) for key, raw in remote.items()}
    ledger, previous = docs["ledger"], docs["previous"]
    coverage = ledger["coverage"]
    assert coverage == previous["coverage"] == dict(requirements=4920, criteria=14521,ownerCriteriaOpen=19,
        scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)
    assert len(ledger["ownerCriteria"]) == 19
    axes = {axis["id"]:axis for axis in ledger["axes"]}
    assert len(axes)==25 and all(axis["open"] for axis in axes.values())
    assert len({name.split("/")[0] for name in axes})==7
    assert all(doc["scientificClosures"] == 0 for key, doc in docs.items() if key not in ("ledger","knowledge","previous"))
    assert docs["ngcControls"]["eligible"] == 0
    assert docs["omegaControls"]["counts"]["eligible"] == 764
    assert docs["localVeto"]["counts"]["control"]["nearestAfter"] == 6
    assert docs["injections"]["summary"]["transient/offCenter/80"]["nearestReadmitted"] == 226
    drizzle=docs["drizzle"]["counts"]
    assert drizzle["transient"] == dict(injected=64,generated=39,nearestReadmitted=27,fourReadmitted=24,anyNeighborVeto=31)
    assert drizzle["persistent"]["injected"] == 52
    flux=docs["differentialFlux"]["summary"]
    assert all(flux[key]["persistentPairsWithinFivePct"]==34 for key in ("recomputed","nearest","four"))
    assert flux["nearest"]["transientLeakedElectrons"] > flux["recomputed"]["transientLeakedElectrons"]
    assert flux["four"]["transientLeakedElectrons"] > flux["recomputed"]["transientLeakedElectrons"]
    bounds=docs["supportBound"]["bounds"]
    assert bounds == dict(recomputed=34,primaryCenter=34,bothCenters=38,primarySupport=35,bothSupports=41)
    cp=(base/"prerequisiti-locali.json").read_bytes()
    readiness=json.loads(cp)
    assert readiness["subjectSha256"]==previous["stream34"]["subjectSha256"]
    assert readiness["admissionRequested"] is False and readiness["nativeExecutions"]==0
    assert readiness["approvalLanesInspected"]["authenticatedApprovalsVerified"] is False
    assert not readiness["approvalLanesInspected"]["adjacentFiles"]
    provenance={key:dict(commit=commit,path="docs/project/"+path,sha256=sha(remote[key]))
                for key,(commit,path,_) in sources.items()}
    scientific_ids=("SATURATION_BLEND/1","SATURATION_BLEND/4")
    knowledge=dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V93",baseline=ledger["baselineKnowledge"],
        baselineSource=provenance["knowledge"],axes=list(scientific_ids),
        finding="The two center-readmission policies increased transient differential leakage without adding any persistent pair within the frozen tolerance.",
        decision="Do not adopt either tested center-readmission policy on the evidence available.",
        scope="One Omega FPR pair, known synthetic support, unchanged pipeline ERR, and retrospective controls. No calibrated photometry.",
        controlPanels={"NGC2808":dict(total=1024,eligible=0),"Omega":docs["omegaControls"]["counts"]},
        drizzle=drizzle,flux=flux,idealSupportBounds=bounds,
        openEvidence=["Independent field and noise context with truth-labelled injections",
                      "Photometry estimated without known artificial support",
                      "Scientific acceptance and native reproducible coverage for the full frozen domain"],
        finalKnowledgeAccepted=False,scientificClosures=0)
    knowledge_raw=encoded(knowledge)
    updates=[dict(axis=name,criterion=axes[name]["closureCriterion"],open=True,
                  evidence=list(sources)[3:]) for name in scientific_ids]
    delta=dict(schema="BKL046_RESIDUAL_EVIDENCE_V93_ADDENDUM", baselineKnowledge=ledger["baselineKnowledge"],
        coverage=coverage, sources=provenance, knowledgeAddendumSha256=sha(knowledge_raw),axisUpdates=updates,
        stream34=dict(subjectSha256=readiness["subjectSha256"],checkpointSha256=sha(cp),
                      checks={key:row["status"] for key,row in readiness["checks"].items()},
                      authenticatedApprovalsVerified=False,admissionRequested=False),
        completeGithubTransferVerified=False,finalKnowledgeAccepted=False,scientificClosuresAdded=0)
    preserve(base/"conoscenza-v93.json",knowledge_raw)
    preserve(base/"rendiconto-v93.json",encoded(delta))
    members={name:(base/name).read_bytes() for name in (
        "README.md","consolida-v93.py","conoscenza-v93.json","rendiconto-v93.json","prerequisiti-locali.json")}
    members.update({f"fonti/{key}.json":raw for key,raw in remote.items()})
    archive=base/"BKL046-rendiconto-v93.zip"
    if not archive.exists():
        with ZipFile(archive,"x",ZIP_DEFLATED) as target:
            for name,raw in members.items():
                target.writestr(name,raw)
    custody=Path(r"U:\coordinatore-r4-bkl046\DSG-Shared-BKL046-rendiconto-v93")
    custody.mkdir(exist_ok=True)
    raw=archive.read_bytes()
    preserve(custody/archive.name,raw)
    for copy in (archive,custody/archive.name):
        with ZipFile(copy) as f:
            assert f.namelist()==list(members) and all(f.read(name)==value for name,value in members.items())
    receipt=encoded(dict(archive=archive.name,copies=2,sha256=sha(raw),members={name:sha(value) for name,value in members.items()}))
    for folder in (base,custody):
        preserve(folder/"custodia.json",receipt)
    print(sha(raw))

if __name__=="__main__":
    main()
