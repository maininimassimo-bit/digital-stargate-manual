"""Bind the PSF control and VM launcher tests to the project status."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys

REPO = "maininimassimo-bit/digital-stargate-manual"
HEAD = "7d63851321721a61b2292c7b956049bf3ed8570f"
KNOWLEDGE = "docs/dsg-conoscenza-bkl046-bkl051-v62-20261206/conoscenza.json"


def pin(path, raw):
    blob = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
    return dict(path=path, gitBlob=blob, length=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def remote(path):
    item = json.loads(subprocess.check_output(
        ["gh", "api", f"repos/{REPO}/contents/{path}?ref={HEAD}"], timeout=20))
    raw = base64.b64decode(item["content"])
    record = pin(path, raw)
    if (item["path"], item["size"], item["sha"]) != (path, record["length"], record["gitBlob"]):
        raise ValueError(f"{path}: GitHub readback differs")
    return record, json.loads(raw)


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()


def main(directory):
    prior, matrix = remote("docs/project/bkl046-matrice-chiusura-riscontri-v25-20261206/matrice.json")
    previous, knowledge = remote("docs/dsg-conoscenza-bkl046-bkl051-v61-20261206/conoscenza.json")
    assert prior["sha256"] == "95d208f38d2a9398f6839372beee60f83d3df126ccc74e976b46adac2351eab8"
    assert previous["sha256"] == "f617311e95f0447cc61f53d372aed1286c17285eb63dc367e477a3cc192962d6"
    assert matrix["latestKnowledgeReconciliation"] == previous
    prescribed = [
        ("bkl046-mars-ztf-seeing-appaiato-20261206", "riscontro.json", "3c56dcb10a758600abbacee1296ef4e2d21904ced017086b30fae84bd26ca165"),
        ("bkl046-mars-ztf-kernel-varianza-discreta-20261206", "riscontro.json", "3afdaf696e7e2ee39f8cfaecfd8e04bbdce50fa16ffd8f165a3fdedcacf21e6b"),
        ("bkl051-f06-preflight-rifiuti-20261206", "riscontro.json", "3c7595118a56dc83a35eb86eb8bcc479934ea666b32ae651bf37dfb4446daaf6"),
        ("bkl051-f06-preflight-rifiuti-20261206", "riscontro-python.json", "35edeb77297531d620c55ff35819bb77fe5d41e6b14c44e9ed49c55b7c1ccd68"),
    ]
    loaded = []
    for folder, name, pin_hash in prescribed:
        record, data = remote(f"docs/project/{folder}/{name}")
        assert record["sha256"] == pin_hash
        loaded.append((record, data))
    (nominal_record, nominal), (compact_record, compact), (node_record, node), (python_record, python) = loaded
    assert compact["priorReportSha256"] == nominal_record["sha256"]
    assert compact["controlledKernelVarianceOnly"] and not compact["empiricalPsfVerified"]
    assert not any(case["nativePixInsightExecution"] for case in (nominal, compact))
    assert node["sourceSha256"] == python["sourceSha256"]
    assert node["nodeExecutableSha256"] == python["nodeSha256"]
    assert len(node["results"]) == 15 and sum(r["expected"] is None for r in node["results"]) == 1
    assert len(python["results"]) == 11 and sum(r["exit"] == 0 for r in python["results"]) == 2
    assert python["actualNodeToPythonProcessBinding"] and python["inventoryAndCoordinatorSimulated"]
    assert not any(case["canonicalAdmissionRequested"] or case["productionPreflightPassed"] for case in (node, python))
    assert (len(matrix["families"]), len(matrix["openAxes"]), len(matrix["openOwnerCriteria"]),
            matrix["scientificClosures"], matrix["criteriaPromoted"]) == (7, 25, 19, 0, 0)
    assert not knowledge["establishedScientificClosuresByTheseRecords"]
    assert not knowledge["BKL051"]["canonicalAdmission"]
    assert knowledge["BKL046"]["marsZtfRepeatability"]["cleanPublicReacquisitionVerified"]
    chosen = compact["variants"][0]
    assert (chosen["kernelRadiusPixels"], chosen["guardRadiusPixels"]) == (1, 1)
    summary = {}
    for before, after in zip(nominal["fields"], chosen["fields"], strict=True):
        assert before["field"] == after["field"]
        summary[before["field"]] = {
            "previousSupport": [case["commonSupportStars"] for case in before["controls"]],
            "compactSupport": [case["commonSupportStars"] for case in after["controls"]],
        }
    assert summary["Orion"]["compactSupport"] == [106, 115, 116]
    knowledge["BKL046"]["marsZtfPsfKernelControl"] = dict(
        sampleSupportByField=summary, empiricalPsfQualified=False, evidence=[nominal_record, compact_record])
    knowledge["BKL051"]["vmEmbeddedPreflightFixtures"] = dict(
        nodeCases=15, embeddedPythonCases=11, actualChildProcessBindingExercised=True,
        productionPreflightPassed=False, canonicalAdmissionRequested=False, evidence=[node_record, python_record])
    knowledge.update(schema="DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V62", inputHeadCommit=HEAD,
                     evidence=[prior, previous, *(r for r, _ in loaded)])
    knowledge_bytes = encoded(knowledge)
    audit = dict(axis="PSF_PIXEL/3", reviewedEvidence=[nominal_record, compact_record],
                 measuredDomain="Controllo ZTF a varianza discreta del kernel fissata, con maschere comuni.",
                 supported="Il kernel più compatto rende misurabili 116 su 137 sorgenti nella terza notte Orion. La variazione fotometrica dipende dal raggio di apertura.",
                 remaining="Misurare la PSF empirica e la trasferibilità fuori campione, con incertezza e confronto nativo.")
    assert audit["axis"] in {row["id"] for row in matrix["openAxes"] if row["open"]}
    family, = [item for item in matrix["families"] if item["family"] == "PSF_PIXEL"]
    assert family["state"] == "OPEN"
    family["reviewedEvidence"].extend(p for p in audit["reviewedEvidence"] if p not in family["reviewedEvidence"])
    matrix["evidenceByAxis"].append(audit)
    matrix.update(schema="BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261206_V26",
                  githubReadBackTip=HEAD, previousClosureMatrix=prior,
                  latestKnowledgeReconciliation=pin(KNOWLEDGE, knowledge_bytes),
                  marsZtfPsfKernelContrasts=[nominal_record, compact_record],
                  bkl051RuntimePreflightFixtures=[node_record, python_record])
    directory.mkdir()
    for name, value in (("conoscenza.json", knowledge_bytes), ("matrice.json", encoded(matrix))):
        with (directory/name).open("xb") as file:
            file.write(value)
        print(name, hashlib.sha256(value).hexdigest())


if __name__ == "__main__":
    main(Path(sys.argv[1]))
