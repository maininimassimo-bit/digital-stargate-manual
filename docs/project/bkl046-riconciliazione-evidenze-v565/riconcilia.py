from hashlib import sha1, sha256
import json
from pathlib import Path

here = Path(__file__).parent
root = here.parent
head = "e26973d96f0057f0614fbac6fdd17c8cfb352d20"
tree_oid = "040632df1f1b158915747be9e720ec168a6c3822"
base_pin = "63dd9483aab5d8e9ec3133daa531df9e4e2b309ed553f8cf09e656d0d7f0f9b6"
tree_pin = "a38bdda1526ca422d9c6a834d23cb073a0fd0e71bff942374c1a8a29a08f4e72"


def digest(data):
    return sha256(data).hexdigest()


def read(path, pin):
    raw = path.read_bytes()
    if digest(raw) != pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


base = json.loads(read(root / "BKL046-riconciliazione-evidenze-v541/matrice-v541.json", base_pin))
ledger = json.loads(read(root / "BKL046-riconciliazione-evidenze-v514/matrice-v514.json", base["baseLedgerSha256"]))
if (base["axesOpen"] != [row["id"] for row in ledger["axes"] if row["open"]]
        or base["ownerCriteriaOpen"] != [row["id"] for row in ledger["ownerCriteria"]
                                        if row["status"] == "NOT_YET_SATISFIED"]
        or base["scopeCounts"] != ledger["scopeCounts"]
        or base["scientificClosures"] != 0 or base["criteriaPromoted"] != 0):
    raise ValueError("Original requirement status differs")
axes = {row["id"]: row for row in ledger["axes"]}
tree = json.loads(read(here / "albero.json", tree_pin))
if tree["sha"] != tree_oid or tree["truncated"]:
    raise ValueError("Incorrect or incomplete Git tree")
blobs = {row["path"]: row for row in tree["tree"] if row["type"] == "blob"}
index = (here / "indice.txt").read_bytes()
verified, records = [], {}
for line in index.decode().splitlines():
    version, local_folder, remote_prefix = line.split("|")
    prefix = remote_prefix + "/"
    leaves = {path[len(prefix):]: meta for path, meta in blobs.items() if path.startswith(prefix)}
    if not leaves or version in records:
        raise ValueError("Missing or repeated evidence set")
    reports = {}
    for leaf, meta in sorted(leaves.items()):
        raw = (root / local_folder / leaf).read_bytes()
        oid = sha1(f"blob {len(raw)}\x00".encode()+raw).hexdigest()
        if oid != meta["sha"] or len(raw) != meta["size"]:
            raise ValueError(f"Remote blob differs: {prefix}{leaf}")
        verified.append({"version": version, "path": prefix+leaf, "sha256": digest(raw),
                         "gitBlob": oid, "bytes": len(raw)})
        if leaf.endswith(".json"):
            reports[leaf] = json.loads(raw)
    records[version] = reports
if set(records) != {f"v{n}" for n in range(542, 565)}:
    raise ValueError("Incomplete version inventory")


def report(n):
    return records[f"v{n}"]["riscontro.json"]


def source_pass(version, model):
    return sum(row["models"][model]["withinTolerance"]
               for pair in report(version)["pairs"] for row in pair["apertures"].values())


restore = report(544)
if not (restore["matchingReplays"] == 2 and not restore["completeGithubTransferVerified"]):
    raise ValueError("Repository transfer scope differs")
for n in (548, 549, 550):
    if report(n)["longFluxRecoveryMeasured"] or report(n)["scientificClosure"]:
        raise ValueError("Unexpected saturated-flux recovery")
sat = [r for exposure in report(545)["results"] for r in exposure["strata"].values()]
saturation = {"dq3": sum(r["dq3"] for r in sat),
              "rawLiteralThresholdMatches": sum(r["rawBeforeOverscan"]["both"] for r in sat),
              "belowProcessedThreshold": sum(r["finiteDq3BelowProcessedHeader"] for r in sat)}
spatial = [entry for row in report(550)["results"] for split in row["splits"]
           for name, entry in split["comparisons"].items() if name in ("8", "12")]
spatial_p95 = [x["spatialHeldP95"] for x in spatial]
kernel = [row for visit in report(563)["visits"].values() for row in visit["held"].values()]
native_sources = [row for pair in report(564)["pairs"] for row in pair["apertures"].values()]
resampled = [row["upstreamComposed"] for pair in report(560)["pairs"] for row in pair["apertures"].values()]
delta = {
    "schema": "BKL046_EVIDENCE_MATRIX_DELTA_V565",
    "baseLedgerSha256": base["baseLedgerSha256"], "baseEvidenceMatrixSha256": base_pin,
    "asOfPr659Head": head, "treeResponseSha256": tree_pin, "sourceIndexSha256": digest(index),
    "verifiedPublicEvidence": verified, "scopeCounts": base["scopeCounts"],
    "axesOpen": base["axesOpen"], "ownerCriteriaOpen": base["ownerCriteriaOpen"],
    "criteriaPromoted": 0, "scientificClosures": 0,
    "noiseFlux1": {
        "status": "OPEN", "criterion": axes["NOISE_FLUX/1"]["closureCriterion"],
        "scienceVisits": len(report(553)["visits"]), "heldSourceCountPerRadius": sum(
            pair["apertures"]["8"]["held"] for pair in report(564)["pairs"]),
        "backgroundCovarianceForeignProgramPassing": sum(
            row["foreignKernelModels"]["covarianceLag24"]["withinTolerance"] for row in kernel),
        "backgroundScalarForeignProgramPassing": sum(
            row["foreignApertureScalarControl"]["withinTolerance"] for row in kernel),
        "backgroundTests": len(kernel), "sourceTests": len(native_sources),
        "sourceForeignKernelBackgroundPassing": source_pass(564, "foreignKernelBackgroundOnly"),
        "sourceForeignScalarBackgroundPassing": source_pass(564, "foreignScalarBackgroundOnly"),
        "resampledSourceComposedPassing": sum(row["withinTolerance"] for row in resampled),
        "remaining": ["Independent calibrated source uncertainty across physical conditions",
                      "Native PixInsight evidence after R4 admission"],
    },
    "saturationBlend3": {
        "status": "OPEN", "criterion": axes["SATURATION_BLEND/3"]["closureCriterion"],
        "saturationTrace": saturation, "spatialScaleP95Range": [min(spatial_p95), max(spatial_p95)],
        "longFluxRecoveryMeasured": False,
        "remaining": ["External flux reference with acceptable held-out calibration",
                      "Physical recovery qualification and uncertainty in the frozen domain"],
    },
    "delivery": {
        "externalReplayReportSha256": restore["resultSha256"], "replayedWithNewRuntime": restore["matchingReplays"],
        "noirlabInputs": restore["inputsAcquiredFromNoirlab"], "pypiWheels": restore["wheelsAcquiredFromPypi"],
        "previousEvidence": base["delivery"], "completeGithubTransferVerified": False,
    },
}
print(json.dumps(delta, indent=2, sort_keys=True, allow_nan=False))
