import base64
from copy import deepcopy
from hashlib import file_digest, sha256
import json
from pathlib import Path, PurePosixPath
from shutil import copyfile
from subprocess import check_output
from zipfile import ZipFile, ZIP_DEFLATED

repo = "maininimassimo-bit/digital-stargate-manual"
branch = "docs/bkl046-spatial-stats-native-control-20261113"
head = "ea716763c22c521b14086e6c64ef29829cfd2997"
parent = "750acfedb4f58ac6a395245686a96fc384df5a73"
project = "docs/project/"
prior = project + "bkl046-residual-evidence-v89/"
remote = project + "bkl046-residual-evidence-v90/"
physical = Path(r"U:\coordinatore-r4-bkl046")
local = Path(__file__).resolve().parent
prior_zip = "BKL046-rendiconto-v89.zip"
prior_hash = "36f90c8873e2fbaba1c1902f77529872fd89b03d27bb3ab64a632d94882204ba"
historic = "bkl046-ngc104-f502n-campagne-indipendenti-v1/"
uvis = "bkl046-ngc2808-uvis-f814w-maschere-v1/"
historical_pin = "f99683129abbec48b28b70e20a8cf1d61290275a7bc13221cee97b2ef7a42bb9"
uvis_pin = "508fa6fb86a4ffb3135b6db2aa04ac992eefbdd5ee4a715f3cae3f4667ec28f6"

groups = (
    ("acsHistoricalF502n", "historicalDetectorSaturation", ["SATURATION_BLEND/1"],
     "affa5ab0c654c81f31b97aae42b90d6f9df96f46", historic,
     Path(r"O:\BKL046-F502N-campagne-indipendenti-v1"),
     "BKL046-F502N-campagne-indipendenti-v1.zip", historical_pin,
     ("riscontro-impronte-f502n-storico.json", "riscontro-carica-14398.json", "riscontro-carica-17656.json")),
    ("acsF502nDq", "counterfactualDqSensitivity", ["SATURATION_BLEND/1", "SATURATION_BLEND/4"],
     "39297c87f44dd945d7bae999897dd6e3eaa64940", "bkl046-ngc104-direct-charge-f502n-v1/",
     Path(r"O:\BKL046-ACS17979-visite-riuscite-v1"), "NGC104-F502N-sensibilita-dq.zip",
     "22109ada4ce9a51864fb221572b4da6fd8c6aad54c7235950e45878cccb0e5dd",
     ("riscontro-sensibilita-dq-f502n.json",)),
    ("uvisF814wMasks", "recomputedMasksRealExposures", ["SATURATION_BLEND/1", "SATURATION_BLEND/4"],
     "f12a1ea29b4b5fc922dd236d5ec89d8f5499e66d", uvis,
     Path(r"O:\BKL046-NGC2808-F814W-UVIS-maschere-v1"),
     "UVIS-F814W-esito-maschere.zip", uvis_pin,
     ("esito-guest.json", "riscontro-flusso-uvis-maschere.json")),
)

def dump(data):
    return (json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()

def digest(data):
    return sha256(data).hexdigest()

def file_hash(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()

def api(path, *args, payload=None):
    return json.loads(check_output(["gh", "api", path, *args], input=payload))

def fetch(path, ref):
    obj = api(f"repos/{repo}/contents/{path}?ref={ref}")
    if obj.get("encoding") != "base64":
        obj = api(f"repos/{repo}/git/blobs/{obj['sha']}")
    return base64.b64decode(obj["content"])

def archived(name, expected):
    path, = physical.glob("*/" + name)
    assert file_hash(path) == expected, path
    return path

def put(path, data):
    with path.open("xb") as stream:
        stream.write(data)

def main():
    assert api(f"repos/{repo}/commits/{branch}")["sha"] == head
    parent_local = Path(r"O:\BKL046-rendiconto-v89")
    parent_archive = archived(prior_zip, prior_hash)
    assert file_hash(parent_local / prior_zip) == prior_hash
    sources = {}
    with ZipFile(parent_archive) as old:
        for name in ("rendiconto.json", "conoscenza.json"):
            data = fetch(prior + name, parent)
            assert data == old.read(name) == (parent_local / name).read_bytes()
            sources["parent/" + name] = data
    old_ledger = json.loads(sources["parent/rendiconto.json"])
    old_knowledge = json.loads(sources["parent/conoscenza.json"])
    assert old_ledger["schema"] == "BKL046_RESIDUAL_EVIDENCE_APPENDIX_V89"
    assert old_ledger["coverage"] == dict(requirements=4920, criteria=14521, ownerCriteriaOpen=19,
        scientificFamiliesOpen=7, scientificAxesOpen=25, scientificClosures=0)
    assert len(old_ledger["axes"]) == 25 and all(row["open"] for row in old_ledger["axes"])
    assert len(old_ledger["ownerCriteria"]) == 19
    assert all(row["status"] == "NOT_YET_SATISFIED" for row in old_ledger["ownerCriteria"])
    assert not old_ledger["nativeExecutionsAdded"] and not old_ledger["scientificClosuresAdded"]
    assert not old_ledger["finalKnowledgeAccepted"] and not old_ledger["completeGithubTransferVerified"]
    added = []
    findings = {}
    for key, level, axes, ref, folder, staging, name, pin, filenames in groups:
        path = archived(name, pin)
        reports = []
        for filename in filenames:
            git_path = project + folder + filename
            data = fetch(git_path, ref)
            with ZipFile(path) as archive:
                member, = [n for n in archive.namelist() if PurePosixPath(n).name == filename]
                assert data == archive.read(member) == (staging / filename).read_bytes(), filename
            copied = key + "-" + filename
            sources["fonti/" + copied] = data
            reports.append(dict(path=git_path, sha256=digest(data), archiveSha256=pin,
                archiveName=name, archiveMember=member, copiedReport=copied))
            findings[filename] = json.loads(data)
        added.append(dict(id=key, level=level, axes=axes, commit=ref, reports=reports))
    joined = "INCROCIO-RIPRODUCIBILITA.md"
    joined_path = project + historic + joined
    data = fetch(joined_path, head)
    assert data == (archived(groups[0][6], historical_pin).parent / joined).read_bytes()
    sources["fonti/" + joined] = data
    added.append(dict(id="saturationCrossCampaign", level="crossCampaignIdentityReconciliation",
        axes=["SATURATION_BLEND/1","SATURATION_BLEND/4"], commit=head,
        reports=[dict(path=joined_path, sha256=digest(data), copiedReport=joined,
                      physicalSidecar=joined)]))
    prog1, prog2 = (findings[f"riscontro-carica-{p}.json"] for p in ("14398","17656"))
    uv = findings["riscontro-flusso-uvis-maschere.json"]
    dq = findings["riscontro-sensibilita-dq-f502n.json"]
    assert (prog1["withinFivePct"], prog1["uniquePassingSources"], prog2["withinFivePct"]) == (5,3,0)
    assert findings["esito-guest.json"]["maskFiles"] == 8
    assert uv["withinFivePct"] == 0 and len(uv["records"]) == 124
    assert dq["variants"]["allFrames"]["withinFivePct"] == 0
    assert all(x.get("scientificClosures", 0) == 0 for x in findings.values())
    result = dict(acsF502n=dict(measuredGO14398=5, distinctGO14398=3, measuredGO17656=0,
        crossCampaignReplicas=0, onlyBit4096DiagnosticQualified=0),
        uvisF814w=dict(masks=8, tested=124, statuses=uv["statuses"], qualified=0),
        pending=["Independent detector-coverage replication", "UVIS core/trail veto attribution",
                 "Applicable native execution and uncertainty"])
    ledger = deepcopy(old_ledger)
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_APPENDIX_V90",
        parentLedgerSha256=digest(sources["parent/rendiconto.json"]),
        evidence=ledger["evidence"]+added)
    for row in ledger["axes"]:
        row["newEvidence"] += [x["id"] for x in added if row["id"] in x["axes"]]
    for before, after in zip(old_ledger["axes"],ledger["axes"],strict=True):
        assert {k:v for k,v in before.items() if k!="newEvidence"} == {
            k:v for k,v in after.items() if k!="newEvidence"}
        assert after["newEvidence"][:len(before["newEvidence"])] == before["newEvidence"]
    assert ledger["ownerCriteria"] == old_ledger["ownerCriteria"]
    knowledge = deepcopy(old_knowledge)
    knowledge.update(schema="BKL046_KNOWLEDGE_SUPPLEMENT_V90",
        parentLedger=dict(commit=parent, sha256=ledger["parentLedgerSha256"]),
        sourceIndex=dict(commit=head, sha256=digest(dump(added))), evidence=added, findings=result)
    report = {
        "README.md": ("# BKL-046 · Rendiconto v90 e supplemento alla conoscenza v1.171\n\n"
        "Il supplemento riconcilia le prove offline ACS/F502N e WFC3/UVIS/F814W con il rendiconto v89. "
        "Cinque misure GO-14398 su tre stelle superano il criterio fotometrico. GO-17656 resta senza "
        "misure valide e il solo flag 4096 non risolve i limiti GO-17979. Le otto maschere UVIS "
        "rigenerate portano dieci casi in più al controllo del supporto comune, con zero misure idonee.\n\n"
        "Sono aggiornati gli assi SATURATION_BLEND/1 e SATURATION_BLEND/4. Restano aperti sette "
        "famiglie, 25 assi e 19 criteri Owner. La consegna finale e la validazione nativa restano aperte.\n").encode(),
        "rendiconto.json": dump(ledger), "conoscenza.json": dump(knowledge),
        "fonti.json": dump(added), "riconcilia.py": Path(__file__).read_bytes(),
    }
    package = {**sources, **report}
    name = "BKL046-rendiconto-v90.zip"
    target = local / name
    with ZipFile(target, "x", ZIP_DEFLATED) as archive:
        for member, content in package.items():
            archive.writestr(member, content)
    with ZipFile(target) as archive:
        assert archive.namelist() == list(package)
        assert all(archive.read(n) == data for n, data in package.items())
    pin = file_hash(target)
    path = physical / ("DSG-Shared-BKL046-rendiconto-v90-" + pin[:12])
    path.mkdir()
    clone = path / name
    with target.open("rb") as src, clone.open("xb") as dst:
        dst.write(src.read())
    assert file_hash(clone) == pin
    receipt = dump(dict(archiveH=path.name+"/"+name, archiveKHostedO=str(target),
        archiveSha256=pin, reportSha256=digest(report["rendiconto.json"]), sourceFiles=len(sources),
        ledgersCompared=["v89","v90"], scientificClosures=0))
    put(path/"custodia.json", receipt)
    put(local/"custodia.json", receipt)
    report["custodia.json"] = receipt
    query = "mutation($input:CreateCommitOnBranchInput!){createCommitOnBranch(input:$input){commit{oid url}}}"
    entries = [dict(path=remote+n,contents=base64.b64encode(data).decode()) for n,data in report.items()]
    req = dict(query=query,variables=dict(input=dict(branch=dict(repositoryNameWithOwner=repo,branchName=branch),
        expectedHeadOid=head,message=dict(headline="docs(BKL-046): reconcile saturation evidence in residual ledger v90"),
        fileChanges=dict(additions=entries))))
    commit = api("graphql","--input","-",payload=dump(req))["data"]["createCommitOnBranch"]["commit"]
    assert all(fetch(remote+n,commit["oid"]) == data for n,data in report.items())
    assert api(f"repos/{repo}/commits/{branch}")["sha"] == commit["oid"]
    print(json.dumps(dict(commit=commit, archiveSha256=pin, archiveH=str(clone), sources=len(sources),
                          coverage=ledger["coverage"])))

if __name__ == "__main__":
    main()

