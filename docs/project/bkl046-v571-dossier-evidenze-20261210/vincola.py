"""Verify the current decision inputs and bind the published evidence without moving the capsule."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parent
REPO = "maininimassimo-bit/digital-stargate-manual"
COMMIT = "6da0e11fa8f566af248824be5f812da41c50aabe"
DRAFT_PIN = "7a0c26bc0f9672ddd616de71a0b6979d0391e70563b9580455411cef22e1e234"
REPLAY_PIN = "b0dd2d233a4e07b398a4495a22cfcb340567cd6b875afc057e0faa63e5c76a4e"
H = Path("U:/coordinatore-r4-bkl046")
K = Path("O:/")
EVIDENCE = {
    "Gaia-Crossmatch-20261210": ("3763645a639279ca8a63afe6043d50aad574e166", "Riga TAP Gaia DR3 e Hipparcos"),
    "GaiaXP-Termini-Prodotto-20261209": ("09ce9c14285e803853580c523141e949199e40f2", "Due prodotti Gaia XP"),
    "GaiaXPy-Licenza-Incorporata-20261209": ("cdce8c273eabeb22d3e772ad1d3ea5ed2f104e24", "Licenza GaiaXPy nei sorgenti"),
    "SDSS-Righe-20261210": ("ed5a1d6689cf7a4d42cdc9f571f3dd91541b0a68", "Sei righe SDSS DR3"),
    "Script-Perimetro-20261210": ("9d2155d5c9a9f54e67caef925dc9ddab2895db97", "Quattro script e percorsi locali"),
    "Verifica-Decisione-20261210": ("f703297420b6872058517c39d8b9a8eba79bba4c", "Verifica della platea privata"),
}


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def data(path, expected):
    raw = path.read_bytes()
    need(sha256(raw).hexdigest() == expected, f"Frozen input differs: {path.name}")
    return raw


def evidence():
    result = []
    for leaf, (blob, description) in EVIDENCE.items():
        path = f"docs/project/bkl046-v571-{leaf.lower()}/riscontro.json"
        local = (ROOT.parent / f"BKL046-v571-{leaf}/riscontro.json").read_bytes()
        read = subprocess.run(["gh", "api", f"repos/{REPO}/contents/{path}?ref={COMMIT}"],
                              capture_output=True, timeout=15, check=True)
        metadata = json.loads(read.stdout)
        need(metadata["sha"] == blob and metadata["path"] == path and metadata["type"] == "file",
             "Published evidence identity differs")
        git = subprocess.run(["git", "hash-object", "--no-filters", "--stdin"], input=local,
                             capture_output=True, timeout=5, check=True)
        need(git.stdout.decode().strip() == blob and len(local) == metadata["size"], "Local evidence differs")
        result.append({"reference": f"https://github.com/{REPO}/blob/{COMMIT}/{path}",
                       "description": description, "sha256": sha256(local).hexdigest()})
    return result


def write(path, row):
    with path.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(row, writer, sort_keys=True, indent=2, ensure_ascii=False)
        writer.write("\n")


if __name__ == "__main__":
    from io import BytesIO

    with ZipFile(BytesIO(data(H / "BKL046-v571-dossier-decisione-v1.zip", DRAFT_PIN))) as archive:
        draft = json.loads(archive.read("decisione-da-completare.json"))
    remote = json.loads(data(K / "BKL046-v571-Rilettura-Remota-Combinata-20261206/riscontro-aggregato.json", REPLAY_PIN))
    fresh = json.loads((ROOT / "riscontro.json").read_bytes())
    need(fresh["subject"] == draft["subject"] and fresh["privateAudienceMatchedTwice"] and
         fresh["capsuleCopiesVerified"] == 2 and not fresh["uploadAuthorized"] and not fresh["publisherInvoked"],
         "Current decision scope differs")
    counts = remote["counts"]
    need((counts["directGit"] + counts["remainingDirect"], counts["nestedGit"] +
          counts["nestedPublishedNPZ"] + counts["remainingNested"]) == (32, 69), "Transfer scope differs")
    result = {"subject": draft["subject"], "evidence": evidence(), "remoteCounts": counts,
              "residualOccurrenceClass": remote["remainedByPriorProvenance"], "priorReadbackCommit": remote["verifiedCommit"],
              "matchingPrivateAssets": fresh["matchingAssetCount"], "ownerDecisionRecorded": False,
              "distributionCleared": False, "publisherInvoked": False}
    write(ROOT / "indice-evidenze.json", result)
    keys = ("repository", "id", "visibility", "audienceSha256")
    draft = {"schema": "BKL046_V571_DISTRIBUTION_DECISION_V1", "subject": draft["subject"],
             "destination": {key:draft["destination"][key] for key in keys}, "approved": None, "purpose": None,
             "useRestrictions": None, "mixedContentEvidence": None, "localIdentifiersEvidence": None,
             "ifScopeChanges": "HOLD"}
    write(ROOT / "decisione-riservata-da-completare.json", draft)
