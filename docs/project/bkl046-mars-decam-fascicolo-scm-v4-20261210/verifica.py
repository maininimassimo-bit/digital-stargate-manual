"""Reconcile the DECam SCM candidate sources against GitHub and both archives."""

import argparse
from base64 import b64decode
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1, sha256
import io
import json
from pathlib import Path
import re
import subprocess
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parent.parent
REPO = "maininimassimo-bit/digital-stargate-manual"
PREFIX = "BKL046-MARS-DECam-"
SUFFIX = "-20261210"
OPERATION = "BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001"
TRUST = "fb77a6a007f3f49f12832c0d36aec1c01fc5c2e852b8373f0cddb59a4b313906"
PARTS = {
    "Fascicolo-Revisione-V4": ("958fa97eef354d64e57e859faf53e366686894e1",
                              "0dcc3c32bf0f7a79b951c38927bf794979f5c135f44d99874de3dadc435c92e8",
                              ("README.md", "manifest.json", "verifica.py")),
    "Bootstrap-Padre-V4": ("63fd4a39be03b52058940ef5a05867450b2778bd",
                           "664d77fc0359475516f47ead1f1c8c786345bffd885a2404ab55b4a9e0c60413",
                           ("launcher-sorgenti.zip", "manifest-candidato.json", "riscontro-fd3.json")),
    "Sessione-V4-Integrata": ("bf1ccea8278eee0665d08b0ec0312e14e9de0942",
                            "0c57ab44fd7ab2b8bd19e8fb853af3a13d64742ed60060506f3141ddb262bf01",
                            ("README.md", "sessione.cjs", "riscontro.json")),
    "Identita-V4": ("55a47ac63f0ed67fa018fc40fdaf122a2b0f00fb",
                    "a6ac68345b112f6f9f4610b64623e775209f82315813ecc4846f0c6e878adde9",
                    ("trust-candidato.json", "servizi-verificati.json")),
    "Ciclo-Pipe-V4": ("e5bbe206cae37d1b43fd279f81bd8d835ef456e0",
                     "daddb167f97822c11712e73b2347b604886f81ade98784ab3b7640f5f1bf6d22",
                     ("README.md", "collauda.cjs", "verifica.py", "riscontro.json", "replica.json", "verifica.json")),
    "Legame-SCM-V4": ("d9b1fa21d361fd137dd9bb4fd757c290e8349cd6",
                     "eff43ae362f9230d19e2f1cb3a0f35bd0611187f217b86a48746e6a3fcafa630",
                     ("README.md", "scm.py", "ponte.py", "trasporto.cjs", "collauda-scm.py", "collauda-pipe.cjs",
                      "riscontro-scm.json", "riscontro-pipe.json")),
    "Token-Operatore-V4": ("64b7828738376fd6bd14adb9c0171d6b64e8e75c",
                          "8c56f1a5e3a3cd02f9e8ea50b488331aef1512879e18382856d3ce04d1b5f763",
                          ("README.md", "token_operatore.py", "collauda.py", "riscontro.json", "replica.json")),
    "Broker-Operatore-V4": ("a93322066b87dbee2e4366072f9817bb6228c192",
                           "a6b45619e14c49abfa50f70b7c19b7b5220d12253c971765b1a5a4bacc1cb3b4",
                           ("README.md", "broker.py", "fixture.py", "collauda.cjs", "collauda-vincoli.py",
                            "riscontro-vincoli.json", "riscontro-pipe.json")),
    "Firmatario-Operativo-V4": ("f4535a8566163d10408857719632d8b7c31d7df8",
                               "408317dcad17366b4ffebba34c58fa5bda952b1a2d04e234bd4eef7ab5fc0060",
                               ("README.md", "firmatario.cjs", "collauda.cjs", "collauda-rifiuti.cjs",
                                "riscontro.json", "riscontro-rifiuti.json")),
    "Attesa-Pipe-V4": ("218688b7041bc64c0d051816ab95e69b8ec9cfb5",
                       "2dae051e2ae2ce2a93ecd151ad7483e7149f334128b4d4e489b29b40044f291d",
                       ("README.md", "attesa.py", "ponte.py", "trasporto.cjs", "fixture.py",
                        "collauda-attesa.py", "collauda-ponte.cjs", "riscontro-attesa.json", "riscontro-ponte.json")),
    "Mandati-SCM": ("a8ab509c2dd03b5059c81dc8f681f0f184c6c1d5",
                    "9c666709d11f9e4f664ac7d994335f3dd3d45d508e326c5c2ef159df34f3bd28",
                    ("broker_mandati.py", "riscontro.json")),
}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def encode(value):
    return (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n").encode()


def archive_members(folder, roots, expected_sha, names):
    first, second = [root.joinpath(folder + ".zip").read_bytes() for root in roots]
    require(first == second and digest(first) == expected_sha, f"Archived bytes differ: {folder}")
    with ZipFile(io.BytesIO(first)) as archive:
        inventory = archive.namelist()
        require(len(inventory) == len(set(inventory)) and all(name in inventory for name in names),
                f"Archive inventory differs: {folder}")
        return {name: archive.read(name) for name in names}


def github(gh, folder, name, commit, stored):
    relative = f"docs/project/{folder.lower()}/{name}"
    result = subprocess.run([gh, "api", f"repos/{REPO}/contents/{relative}?ref={commit}"],
                            check=True, capture_output=True, timeout=30)
    blob = json.loads(result.stdout)
    require(blob["type"] == "file" and blob["path"] == relative and blob["encoding"] == "base64",
            f"GitHub object differs: {relative}")
    raw = b64decode("".join(blob["content"].splitlines()), validate=True)
    oid = sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
    require(raw == stored == (ROOT / folder / name).read_bytes() and
            len(raw) == blob["size"] and oid == blob["sha"], f"Published file differs: {relative}")
    return (folder, name), raw, {"commit": commit, "path": relative, "blob": oid,
                                 "sha256": digest(raw), "size": len(raw)}


def audit_evidence(files):
    def get(part, name="riscontro.json"):
        return json.loads(files[PREFIX + part + SUFFIX, name])

    before = get("Fascicolo-Revisione-V4", "manifest.json")
    require(before["schema"] == "BKL046_DECAM_V4_REVIEW_INPUTS_V1" and before["trustCandidateSha256"] == TRUST
            and before["operation"] == OPERATION and before["installationReady"] is False, "Previous review scope")
    bootstrap = get("Bootstrap-Padre-V4", "manifest-candidato.json")
    launcher = files[PREFIX + "Bootstrap-Padre-V4" + SUFFIX, "launcher-sorgenti.zip"]
    require(bootstrap["archive"] == {"sha256": digest(launcher), "size": len(launcher)}
            and bootstrap["nativeLaunchQualified"] is False
            and digest(files[PREFIX + "Identita-V4" + SUFFIX, "trust-candidato.json"]) == TRUST,
            "Frozen launcher or trust drift")
    cycles = get("Ciclo-Pipe-V4", "verifica.json")
    require(len(cycles["replicas"]) == 2 and cycles["qualifiedForProduction"] is False
            and len({row["reservation"] for row in cycles["replicas"]}) == 2
            and all(row["releaseCalls"] == 1 and row["negativeReleaseCalls"] == 0 for row in cycles["replicas"]),
            "Replica cycle evidence")
    for leaf, row in zip(("riscontro.json", "replica.json"), cycles["replicas"], strict=True):
        require(row["reportSha256"] == digest(files[PREFIX + "Ciclo-Pipe-V4" + SUFFIX, leaf]), "Replica proof digest")
    scm = get("Legame-SCM-V4", "riscontro-scm.json")
    require(scm["actualReadbackTwice"] and scm["pidDriftRejected"] and scm["productionQualified"] is False
            and scm["observedService"]["state"] == 1 and scm["observedService"]["pid"] == 0,
            "Installed service observation scope")
    token = get("Token-Operatore-V4")
    require(token["nativeRestrictedTokenRejected"] and token["custodyBoundaryRejected"]
            and token["productionTokenObserved"] is False and token["vaultOpened"] is False, "Token fixture scope")
    signed = get("Firmatario-Operativo-V4")
    require(signed["cases"][0]["vaultReads"] == 3 and signed["cases"][1]["vaultReads"] == 2
            and signed["cases"][0]["releaseCalls"] == 1 and signed["cases"][1]["releaseCalls"] == 0
            and signed["canonicalAdmissionRequested"] is False, "Signer session evidence")
    broker = get("Broker-Operatore-V4", "riscontro-pipe.json")
    waited = get("Attesa-Pipe-V4", "riscontro-ponte.json")
    expected = {"healthy": ["START_NATIVE", "CLOSE_NATURAL"], "altered_signature": [],
                "wrong_peer": [], "lease_drift": []}
    for report in (broker, waited):
        require({row["mode"]: row["acknowledgements"] for row in report["checks"]} == expected
                and report["canonicalAdmissionRequested"] is False and report["pixInsightStarted"] is False,
                "Broker confirmation evidence")
    waiting = get("Attesa-Pipe-V4", "riscontro-attesa.json")
    require(waiting["twoActualWindowsReadinessGaps"] and waiting["absentPipeTimedOutBeforeReply"],
            "Pipe readiness evidence")


def main_manifest(gh, roots):
    jobs = []
    archive_rows = []
    for part, (commit, pin, names) in PARTS.items():
        require(re.fullmatch(r"[a-f0-9]{40}", commit) is not None, "Commit pin")
        folder = PREFIX + part + SUFFIX
        archived = archive_members(folder, roots, pin, names)
        archive_rows.append({"name": folder + ".zip", "sha256": pin, "copiesVerified": 2})
        jobs.extend((gh, folder, name, commit, archived[name]) for name in names)
    files, rows = {}, []
    with ThreadPoolExecutor(max_workers=5) as pool:
        for key, raw, row in pool.map(lambda job: github(*job), jobs):
            files[key] = raw
            rows.append(row)
    audit_evidence(files)
    published_key = (PREFIX + "Mandati-SCM" + SUFFIX, "broker_mandati.py")
    runtime_key = (PREFIX + "Ordine-Avvio-SCM" + SUFFIX, "broker_mandati.py")
    alias = (ROOT / runtime_key[0] / runtime_key[1]).read_bytes()
    require(alias == files[published_key], "Runtime pipe source differs from the published alias")
    files[runtime_key] = alias
    result = {"schema": "BKL046_DECAM_SCM_REVIEW_BUNDLE_V1", "operation": OPERATION,
              "trustCandidateSha256": TRUST, "publishedFiles": rows, "componentArchives": archive_rows,
              "runtimeAliases": [{"runtime": "/".join(runtime_key), "source": "/".join(published_key),
                                  "sha256": digest(alias)}],
              "serviceDispatched": False, "deploymentAuthorized": False, "canonicalAdmissionRequested": False,
              "scientificClosure": False, "remaining": ["INSTALLED_RUNTIME_COMPOSITION",
                  "OWNER_TRUST_ATTESTATION", "INDEPENDENT_ARB_AND_RQ", "SIGNED_DEPLOYMENT",
                  "OPERATIVE_SESSION_ZERO_QUALIFICATION", "CANONICAL_R4_ADMISSION"]}
    return result, files


def bundle(manifest, files):
    material = {"manifest.json": encode(manifest)}
    material.update({"/".join(key): value for key, value in files.items()})
    stream = io.BytesIO()
    with ZipFile(stream, "w", compression=ZIP_DEFLATED, compresslevel=6) as archive:
        for name, raw in sorted(material.items()):
            info = ZipInfo(name, date_time=(2026, 12, 10, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            archive.writestr(info, raw, compresslevel=6)
    data = stream.getvalue()
    with ZipFile(io.BytesIO(data)) as archive:
        require(archive.testzip() is None and set(archive.namelist()) == set(material)
                and all(archive.read(name) == raw for name, raw in material.items()), "Review bundle readback")
    return data


def keep(path, raw):
    if path.exists():
        require(path.read_bytes() == raw, f"Existing review artifact differs: {path.name}")
    else:
        with path.open("xb") as file:
            file.write(raw)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gh", required=True)
    parser.add_argument("--h", type=Path, required=True)
    parser.add_argument("--k", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    manifest, files = main_manifest(args.gh, (args.h, args.k))
    archive = bundle(manifest, files)
    keep(args.output / "manifest.json", encode(manifest))
    keep(args.output / "fascicolo.zip", archive)
    print(json.dumps({"publishedFilesVerified": len(manifest["publishedFiles"]),
                      "archivePairsVerified": len(PARTS), "bundleSha256": digest(archive)}, indent=2))


if __name__ == "__main__":
    main()
