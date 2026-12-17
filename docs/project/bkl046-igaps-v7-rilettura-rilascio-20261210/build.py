"""Build the separate v7 IGAPS candidate from the exact v6 package."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parent
OLD = Path("O:/BKL046-IGAPS-candidata-revisione-v6/build-a/BKL046-IGAPS-candidata-revisione-v6.zip")
OLD_PIN = "d3a18d5925dfce85707f1f549889765203e21d244b35104078c99f94c347b039"
OLD_SUBJECT = "f5c1f361c236f0af355dae5bf4d401cb35ca4623ba31752b5c407e1cd29a6766"
NODE_PIN = "b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484"
BEFORE = "archiveSha256:proof.archiveSha256,releaseSha256:receipt.releaseSha256,released:true};"
AFTER = ("archiveSha256:proof.archiveSha256,releaseSha256:receipt.releaseSha256,\n"
         "      releaseAcknowledgementVerified:receipt.acknowledgementVerified,released:true};")


def digest(raw):
    return sha256(raw).hexdigest()


def json_bytes(record):
    return (json.dumps(record, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def write(path, raw):
    with path.open("xb") as target:
        target.write(raw)


def run(node, *args):
    return subprocess.run([str(node), *map(str, args)], check=True,
                          capture_output=True, timeout=30).stdout


def main(node):
    if digest(OLD.read_bytes()) != OLD_PIN or digest(node.read_bytes()) != NODE_PIN:
        raise ValueError("Frozen candidate or Node runtime differs")
    with ZipFile(OLD) as bundle:
        subject_raw = bundle.read("launcher-subject.json")
        if digest(subject_raw) != OLD_SUBJECT:
            raise ValueError("Frozen v6 subject differs")
        subject = json.loads(subject_raw)
        originals = {name: bundle.read(name) for name in subject["memberSha256"]}
    if len(originals) != 57 or {name: digest(raw) for name, raw in originals.items()} != subject["memberSha256"]:
        raise ValueError("Frozen v6 members differ")
    launcher = originals["launcher.cjs"].decode()
    if launcher.count(BEFORE) != 1:
        raise ValueError("Frozen launcher return differed")
    members = {**originals, "release_guard.cjs": (ROOT / "release_guard.cjs").read_bytes(),
               "launcher.cjs": launcher.replace(BEFORE, AFTER).encode()}
    changes = sorted(name for name, raw in members.items() if raw != originals[name])
    if changes != ["launcher.cjs", "release_guard.cjs"]:
        raise ValueError("Unexpected candidate delta")
    subject.update(memberSha256={name: digest(raw) for name, raw in members.items()},
                   status="PENDING_EXACT_INDEPENDENT_REVIEW_AND_NATIVE_QUALIFICATION")
    launch = json_bytes(subject)
    pin = digest(launch)
    request = (
        "# BKL-046 | Candidata IGAPS v7\n\n"
        f"Soggetto SHA-256 `{pin}`. Candidata precedente `{OLD_SUBJECT}`.\n\n"
        "Una sola richiesta di rilascio dopo uscita normale verificata. "
        "Rilettura canonica anche quando la conferma sul canale è assente. "
        "L'esito autorizza la conclusione solo con ricevuta canonica verificata. "
        "Se la rilettura fallisce il rilascio resta non verificato.\n\n"
        "Servono ARB e RQ per questo soggetto, la distribuzione, l'iscrizione "
        "firmata e l'ammissione R4 per la prova nativa.\n"
    ).encode()
    delivery = {**members, "launcher-subject.json": launch, "RICHIESTA-REVISIONE.md": request}
    fixture = json.loads(run(node, ROOT / "collaudo.cjs"))
    if (fixture["oldLostAckReadbackCalls"] or fixture["realCoordinatorTouched"] or
            fixture["conclusiveCases"] != 3 or fixture["rejectedCases"] != 4):
        raise ValueError("Release test did not verify both branches")

    check = """
const assert = require('node:assert/strict');
const path = require('node:path');
const root = process.argv[1];
const open = require(path.join(root, 'candidate_entry.cjs')).openCandidate;
const loaded = open(root, process.argv[2]);
assert.equal(Object.keys(loaded.source.modules).length, 57);
assert.equal(typeof loaded.load('release_guard.cjs').releaseOriginal, 'function');
assert.equal(typeof loaded.load('launcher.cjs').run, 'function');
assert.throws(() => open(root, process.argv[3]), /IGAPS_CANDIDATE_HASH/);
"""
    snapshots = []
    for build in ("build-a", "build-b"):
        folder = ROOT / build
        folder.mkdir()
        for name, raw in sorted(delivery.items()):
            if Path(name).name != name:
                raise ValueError("Nonflat inherited package")
            write(folder / name, raw)
        run(node, "-e", check, folder, pin, OLD_SUBJECT)
        archive = folder / "candidata-igaps-v7.zip"
        with ZipFile(archive, "x") as bundle:
            for name, raw in sorted(delivery.items()):
                bundle.writestr(ZipInfo(name), raw, compress_type=ZIP_DEFLATED, compresslevel=9)
        with ZipFile(archive) as bundle:
            if len(bundle.namelist()) != len(delivery) or {name: bundle.read(name) for name in bundle.namelist()} != delivery:
                raise ValueError("Candidate archive readback differs")
        snapshots.append(archive.read_bytes())
    if snapshots[0] != snapshots[1]:
        raise ValueError("Independent candidate builds differ")
    write(ROOT / "candidata-igaps-v7.zip", snapshots[0])
    write(ROOT / "RICHIESTA-REVISIONE.md", request)
    receipt = {"schema": "BKL046_IGAPS_V7_CANDIDATE_RELEASE_READBACK_V1", "subjectSha256": pin,
               "supersedesSubjectSha256": OLD_SUBJECT, "archiveSha256": digest(snapshots[0]),
               "changedMembers": changes, "pinnedMembers": len(members), "identicalBuilds": 2,
               "testedAgainstInstalledR4": True, "fixture": fixture,
               "independentReviewCompleted": False, "admissionRequested": False, "nativeExecutions": 0}
    data = json_bytes(receipt)
    write(ROOT / "riscontro.json", data)
    print(data.decode(), end="")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("node", type=Path)
    main(parser.parse_args().node)
