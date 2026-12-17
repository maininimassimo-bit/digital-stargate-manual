"""Reconcile the DECam MGC diagnostics and the physical K archives."""

from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest, sha256
import json
from pathlib import Path
import runpy
import sys


ROOT = Path(__file__).resolve().parent
PARENT = "5b27ee8b15562dc6c6e28698fb162041e53b6cf9"
PHYSICAL_K = Path("//172.30.246.1/DSG-K-Work$/BKL046-archivi-scientifici")
SOURCES = {
    "analytic": ("3d3b17c368cc6f16fffd76f94acbd303739a5a49", "BKL046-MARS-MGC-Riferimenti-Fondo",
                 "07a0c49e2ff5d2c6a063ade7facd041399eb963f546df92fddda6627a263cfba", "riscontro.json"),
    "observed": ("f49dbbca85a20036602991368eb929c81f56a790", "BKL046-MARS-MGC-Fondo-Osservato",
                 "8dc3d50cce87a9e309bbd6cf27e11ee2b37b2e7dd88fcf8bbe96cc1adff1c2ee", "riscontro.json"),
    "scale": ("a887f1f183a37495bd2cb4dda90ca9702512ba88", "BKL046-MARS-MGC-Scala-Comune",
              "7208ad954adabae824fd0eba3a2316a16843b4a8faFE946eb84947e1e0cadfd1", "riscontro.json"),
    "bitstream": ("77596d8e1e7875e7e67fa97521a89c9fa2db5853", "BKL046-MARS-MGC-Differenziale-Bitstream",
                  "61dbc530dae9543f9b5af91dd749c1b28596ba6ad9fcab5a77a9c1c642300f03", "riscontro.json"),
    "decamCustody": ("b547d61c7684e570584aa798d17af318ff608a9c", "BKL046-MARS-DECam-Custodia-FITS",
                     "bf93b146f1d5fc98d67cd55bd384fd43e8c200139c643854f00c7b5e09ed94bd", "riscontro.json"),
    "acsCustody": ("5b0d757a86179734304b3fc251c7cfbb5985c69b", "BKL046-Orion-Copia-K-FLC",
                   "815ca20e604e1dafbb223d06e03b56d2257c8077a793f9942e64df549e80ec2e", "riscontro.json"),
    "acsReplay": ("5b0d757a86179734304b3fc251c7cfbb5985c69b", "BKL046-Orion-Copia-K-FLC",
                  "815ca20e604e1dafbb223d06e03b56d2257c8077a793f9942e64df549e80ec2e", "riproduzione-K.json"),
}


def source_jobs():
    archive = ("BKL046-Rendiconto-v443-Orion-F660N-20261209.zip",
               "2ddfea3b4159587be01e1fd7aec62eb4893ac59486aa97a1161d4b9b1c2bc48b")
    for leaf in ("conoscenza-v443.json", "rendiconto-v443.json"):
        yield PARENT, f"docs/project/bkl046-rendiconto-v443/finali/{leaf}", archive, leaf
    for commit, folder, archive_hash, leaf in SOURCES.values():
        name = f"{folder}-20261209"
        yield commit, f"docs/project/{name.lower()}/{leaf}", (f"{name}.zip", archive_hash.lower()), leaf


def verify_decam(custody, manifest_hash):
    root = PHYSICAL_K / "BKL046-MARS-DECam-Custodia-FITS-20261209"
    records = {row["name"]: row for row in custody["verified"]}
    if len(records) != 6 or records["manifest.json"]["sha256"] != manifest_hash:
        raise ValueError("DECam custody is not bound to the injection manifest")
    for name, row in records.items():
        if Path(name).name != name or (root / name).stat().st_size != row["bytes"]:
            raise ValueError(f"DECam length or path differs: {name}")
        with (root / name).open("rb") as stream:
            if file_digest(stream, "sha256").hexdigest() != row["sha256"]:
                raise ValueError(f"DECam digest differs: {name}")
    return records


def metrics(models):
    return {name: {"relativeBackgroundRms": item["background"]["relativeSpatialRmsError"],
                   "extendedSourceRecovery": next(row["recoveryRatio"] for row in item["sources"]
                                                  if row["sigmaPixels"] == 192)}
            for name, item in models.items()}


def reconcile(results):
    analytic, observed, scale, bitstream, decam, acs, replay = (results[name] for name in SOURCES)
    if any(item.get("scientificClosure") or item.get("nativeExecutions", 0) != 0
           for item in results.values()) or decam["nativeAdmissionRequested"]:
        raise ValueError("Unexpected promotion or native execution")
    if set(observed["results"]) != {"728257", "819787"} or len(scale["rejected"]) != 15:
        raise ValueError("Unexpected observations or scale checks")
    acs_count = sum(row["fitsVerified"] for row in acs["inputs"])
    acs_bytes = sum(int(row["bytesVerified"]) for row in acs["inputs"])
    if acs_count != 12 or acs_bytes != 2021414400 or acs["copiesReadBack"] != 2 or not replay["identicalToH"]:
        raise ValueError("ACS archival correction is unsupported")
    return {
        "decamFITS": verify_decam(decam, analytic["inputManifestSha256"]),
        "analyticInjection": metrics(analytic["results"]),
        "observedResidualInjections": {key: metrics(row["modelMetrics"])
                                     for key, row in observed["results"].items()},
        "declaredScaleCases": {"accepted": len(scale["accepted"]), "rejected": len(scale["rejected"])},
        "compressedEvaluatorCases": {"accepted": len(bitstream["accepted"]), "rejected": len(bitstream["rejected"])},
        "acsCustodyCorrection": {"fits": acs_count, "bytes": acs_bytes, "fullFITSOnKVerified": True,
                                 "reportMatchesH": replay["identicalToH"], "replaySha256": replay["rsltSha256"]},
        "nativeExecutions": 0,
        "scientificClosure": False,
    }


def main(output):
    helper = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"
    if sha256(helper.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Evidence verifier differs")
    tools = runpy.run_path(str(helper))
    with ThreadPoolExecutor(max_workers=8) as pool:
        parent_knowledge, parent_ledger, *sources = pool.map(tools["fetch"], source_jobs())
    knowledge, ledger = (json.loads(row[1]) for row in (parent_knowledge, parent_ledger))
    if (ledger["knowledgeSha256"] != parent_knowledge[2]["sha256"]
            or ledger["completeGithubTransferVerified"] or knowledge["finalKnowledgeAccepted"]
            or knowledge["scientificClosures"] != 0 or ledger["scientificClosuresAdded"] != 0):
        raise ValueError("Parent binding or completion state differs")
    if len(ledger["axes"]) != 25 or not all(row["open"] for row in ledger["axes"]):
        raise ValueError("Open scientific axes differ")
    results = {label: json.loads(row[1]) for label, row in zip(SOURCES, sources, strict=True)}
    evidence = reconcile(results) | {"sources": {label: row[2] for label, row in
                                                  zip(SOURCES, sources, strict=True)}}
    axes = [dict(row, additionalEvidenceV444=evidence) if row["id"] == "DIFFUSE_BACKGROUND/2" else row
            for row in ledger["axes"]]
    if sum("additionalEvidenceV444" in row for row in axes) != 1:
        raise ValueError("Diffuse background axis missing")
    knowledge_raw = tools["encode"](dict(knowledge, schema="BKL046_KNOWLEDGE_INCREMENT_V444",
                                         baseVersion=443, parentSha256=parent_knowledge[2]["sha256"],
                                         incrementV444=evidence))
    ledger_raw = tools["encode"](dict(ledger, schema="BKL046_RESIDUAL_LEDGER_V444", axes=axes,
                                      previousLedgerSha256=parent_ledger[2]["sha256"],
                                      knowledgeSha256=tools["sha"](knowledge_raw),
                                      reconciliationV444=evidence))
    output.mkdir()
    (output / "conoscenza-v444.json").write_bytes(knowledge_raw)
    (output / "rendiconto-v444.json").write_bytes(ledger_raw)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
