"""Reconcile immutable BKL-046 evidence published for increments v566–v581."""
from hashlib import sha1, sha256
import json
from pathlib import Path

HEAD = "a41d872bb31e8457a48cc955e4993200d0ce3df9"
TREE = "6227e0f94e28ec236dc4045dbec42853d82986f3"
PINS = {
    "previous": "cb36d6bb86de8faf3785937ed01e17965ba081100d48aed8e112b22a10230986",
    "tree": "b86e64dcd7566417d43bb7fe5a9b3270c07f69673eb8d26ef415b7ed63c327ad",
    "index": "039027fc1d941aac3c141aa1251d9c267f8e09a95d229670277880684db48261",
}
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def read(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def verify_inventory():
    tree = json.loads(read(HERE / "albero.json", PINS["tree"]))
    if tree["sha"] != TREE or tree["truncated"]:
        raise ValueError("Unexpected or truncated Git tree")
    index = read(HERE / "indice.txt", PINS["index"]).decode("ascii").splitlines()
    inventory, reports = [], {}
    for entry in index:
        name, local, location = entry.split("|")
        release = int(name.removeprefix("v"))
        prefix = location + "/"
        leaves = [node for node in tree["tree"] if node["type"]=="blob" and node["path"].startswith(prefix)]
        if not leaves or release in reports:
            raise ValueError(f"Missing or duplicate evidence: {name}")
        reports[release] = {}
        for node in sorted(leaves, key=lambda x:x["path"]):
            leaf = node["path"].removeprefix(prefix)
            raw = (ROOT/local/leaf).read_bytes()
            git_hash = sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()
            if len(raw) != node["size"] or git_hash != node["sha"]:
                raise ValueError(f"Local bytes differ from Git: {node['path']}")
            inventory.append({"version":release,"path":node["path"],"bytes":len(raw),
                              "gitBlob":git_hash,"sha256":sha256(raw).hexdigest()})
            if leaf.endswith(".json"):
                reports[release][leaf] = json.loads(raw)
    if set(reports) != set(range(566,582)):
        raise ValueError("Version coverage differs")
    return inventory, reports


def main():
    before = json.loads(read(ROOT/"BKL046-riconciliazione-evidenze-v565/matrice-v565.json",PINS["previous"]))
    ledger = json.loads(read(ROOT/"BKL046-riconciliazione-evidenze-v514/matrice-v514.json",before["baseLedgerSha256"]))
    axes = [r["id"] for r in ledger["axes"] if r["open"]]
    owner = [r["id"] for r in ledger["ownerCriteria"] if r["status"]=="NOT_YET_SATISFIED"]
    if (axes != before["axesOpen"] or owner != before["ownerCriteriaOpen"] or len(axes)!=25 or len(owner)!=19
            or before["scopeCounts"]!=ledger["scopeCounts"] or before["scientificClosures"] or before["criteriaPromoted"]):
        raise ValueError("Base status drift")
    inventory, reports = verify_inventory()

    def report(release, name="riscontro.json"):
        record = reports[release][name]
        if record.get("scientificClosures") != 0:
            raise ValueError(f"Unexpected closure or unsupported schema: v{release}")
        return record

    history, containers, rights, transferred = [report(n) for n in (566,567,568,569)]
    total = history["historicalReports"]
    published = transferred["transferredHistoricalReportOrdinals"]
    if (containers["historicalReports"]!=total or containers["candidateMatches"]
            or history["completeGitHubTransfer"] or containers["completeGitHubTransfer"]
            or rights["allHistoricalReportsCleared"] or len(set(published))!=len(published)
            or not all(1<=n<=total for n in published)):
        raise ValueError("Unexpected coverage for historical transfer")

    algorithm, api, anchors, selection, identity = [report(n) for n in range(570,575)]
    variants = algorithm["reports"]
    if not (variants["2.1.2"]["reproducesHistoricalAsymmetry"]
            and variants["2.1.5"]["reproducesHistoricalAsymmetry"]
            and variants["2.2.0"]["matchesConditionalCovariance"]
            and api["apiFitsReadbackMatched"] and anchors["independentHoldoutStars"]==0):
        raise ValueError("Unexpected API or calibrated reference evidence")
    calibrated = report(575,"riscontro-confronto-ngsl.json")
    ingress = report(575,"riscontro-coefficienti.json")
    variable, transitions = report(576),report(577)
    saturation = report(578,"riscontro-ripetibilita.json")
    window, third, blurred = [report(n) for n in (579,580,581)]
    if (selection["gaiaCalibrationHoldoutProven"] or identity["calibrationHoldoutFullyEstablished"]
            or calibrated["calibrationHoldoutEstablished"] or variable["causalAttributionEstablished"]
            or transitions["instrumentCauseEstablished"] or saturation["wavelengthOrFluxCalibrated"]
            or window["effectOnCombinedFluxMeasured"] or third["absoluteCalibrationTested"]
            or blurred["kernelIsSourceSpecificGaiaLsf"] or blurred["absoluteFluxTested"]):
        raise ValueError("Scope expanded beyond actual tests")
    roster = {r["sourceId"] for r in calibrated["targets"]}
    if (len(roster)!=9 or roster!={r["sourceId"] for r in ingress["targets"]}
            or roster!={r["sourceId"] for r in variable["targets"]}
            or roster!={r["sourceId"] for r in transitions["targets"]}):
        raise ValueError("Comparison target drift")
    bands = sum(len(r["bins"]) for r in calibrated["targets"])
    if bands!=54 or transitions["v575BandsRecovered"]!=bands or identity["identityConfirmed"]!=len(roster):
        raise ValueError("Band or identity coverage differs")
    by_boo, = [r for r in variable["targets"] if r["target"]=="HD123657"]
    widest = max(x["maxAbsRelativeDifference"] for x in calibrated["bands"])
    registration = {
        "FILTER_COLOR/1":{"status":"OPEN","evidenceVersions":[572,573,574,575,580,581],
                          "remaining":["Bind to original nominal filters and reference roles",
                                       "Run independent cases under a frozen scientific protocol and native path"]},
        "FILTER_COLOR/4":{"status":"OPEN","evidenceVersions":list(range(570,582)),
                          "confirmedGaiaIdentities":len(roster),"comparisonBands":bands,
                          "maximumAbsoluteFluxDifference":widest,
                          "relativeByBooDiagnostic":by_boo["maximumAbsoluteResidualFraction"],
                          "remaining":["Independent calibration provenance and matched observation epochs",
                                       "Separate formal uncertainty from calibration systematics and shared evidence",
                                       "Native endpoint under the R4 coordinator"]},
        "SATURATION_BLEND/3":{"status":"OPEN","evidenceVersions":[577,578,579,580,581],
                              "previousMeasuredRecoveryStatus":before["saturationBlend3"]["longFluxRecoveryMeasured"],
                              "scope":"STIS detector flags and relative spectral shape; no recovery qualification",
                              "remaining":["Absolute external reference and calibrated extraction",
                                           "Held-out intended-domain RGB flux recovery and uncertainty"]},
    }
    delta = {"schema":"BKL046_EVIDENCE_MATRIX_DELTA_V582","asOfPr659Head":HEAD,"gitTree":TREE,
             "treeResponseSha256":PINS["tree"],"sourceIndexSha256":PINS["index"],
             "baseLedgerSha256":before["baseLedgerSha256"],"baseEvidenceMatrixSha256":PINS["previous"],
             "scopeCounts":before["scopeCounts"],"axesOpen":axes,"ownerCriteriaOpen":owner,
             "criteriaPromoted":0,"scientificClosures":0,"axesWithNewEvidence":registration,
             "verifiedPublicEvidence":inventory,
             "delivery":{"historicalReportsVerifiedLocally":total,"newlyTransferredHistoricalOrdinals":published,
                         "reportsOutsideThisVerifiedTransfer":total-len(published),
                         "fullFileOfKnowledgeVerifiedRemotely":False,"completeGithubTransferVerified":False},
             "software":{"versionsWithHistoricalAsymmetry":["2.1.2","2.1.5"],"passingVersion":"2.2.0",
                         "apiSamples":api["samples"],"apiPackedCorrelations":api["packedCorrelations"],
                         "upstreamRelativeFrobeniusDifference":api["relativeFrobeniusDifferenceFromArchivedConditional"]}}
    output = (json.dumps(delta,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    file = HERE/"matrice-v582.json"
    if not file.exists():
        with file.open("xb") as stream:
            stream.write(output)
    if file.read_bytes()!=output:
        raise ValueError("Nonreproducible matrix")
    print(json.dumps({"sha256":sha256(output).hexdigest(),"verified":len(inventory),"versions":len(reports),
                      "axesOpen":len(axes),"ownerCriteriaOpen":len(owner)}))


if __name__ == "__main__":
    main()
