"""Independently verify the existing MARS review package and its current source bytes."""
import hashlib
from io import BytesIO
import json
from pathlib import Path, PurePosixPath, PureWindowsPath
import sys
import zipfile

ARCHIVE = "bd6faab1660b99d40ca7b21ab0d086f67227c4b72ca168acfc447160f3a98b53"
SUBJECT = "b11dd36f2d582f1c4b68d01c6c6292f4cff3774774462ac3bac84b24be9b8532"
MANIFEST = "e2b486fd16151d047a1431b0850fa20e719db76305ad37b14c7066d6e090c383"
RESERVATION = "fe07f35f-ab77-430a-87b7-a529f2187768"
ENTRY = "H/BKL046-MARS-v12-ingresso-produzione-20261204"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_registry(state, index):
    names = {
        "active.json": index["registryAcquiredAndActiveSha256"],
        f"{RESERVATION}-acquired.json": index["registryAcquiredAndActiveSha256"],
        f"{RESERVATION}-original.json": index["registryOriginalSha256"],
    }
    for name, expected in names.items():
        if digest((state / name).read_bytes()) != expected:
            raise ValueError(f"Canonical record changed: {name}")
    try:
        (state / f"{RESERVATION}-released.json").stat()
    except FileNotFoundError:
        return
    raise ValueError("Release now present; re-evaluation required")


def verify(raw, volumes, state):
    if digest(raw) != ARCHIVE:
        raise ValueError("Archive pin differs")
    with zipfile.ZipFile(BytesIO(raw)) as z:
        names = z.namelist()
        if len(names) != 26 or len(set(names)) != 26 or z.testzip() is not None:
            raise ValueError("Archive directory or CRC differs")
        index = json.loads(z.read("indice.json"))
        members = index["members"]
        if set(members) != set(names) - {"indice.json"}:
            raise ValueError("Indexed roster differs")
        if (index["subjectSha256"] != SUBJECT or index["entryManifestSha256"] != MANIFEST
                or index["retainedReservation"] != RESERVATION
                or index["productionTrustAttestationIncluded"]
                or index["signedProductionMandatesIncluded"] or index["authorizesDeployment"]):
            raise ValueError("Index scope differs")
        read_registry(state, index)
        volume_counts = dict.fromkeys(volumes, 0)
        for name, entry in sorted(members.items()):
            path = PurePosixPath(name)
            if path.is_absolute() or ".." in path.parts or path.parts[0] not in volumes:
                raise ValueError("Path outside authorized volumes")
            if any(PureWindowsPath(part).drive or "\\" in part for part in path.parts):
                raise ValueError("Invalid archive path")
            archived = z.read(name)
            source = volumes[path.parts[0]].joinpath(*path.parts[1:]).read_bytes()
            if entry["bytes"] != len(archived) or entry["sha256"] != digest(archived) or source != archived:
                raise ValueError(f"Exact member readback differs: {name}")
            volume_counts[path.parts[0]] += 1
        subject_raw = z.read(f"{ENTRY}/subject.json")
        manifest_raw = z.read(f"{ENTRY}/manifest.json")
        subject, manifest = json.loads(subject_raw), json.loads(manifest_raw)
        if (digest(subject_raw) != SUBJECT or digest(manifest_raw) != MANIFEST
                or subject["entryManifestSha256"] != MANIFEST or subject["bootId"] != manifest["bootId"]
                or subject["reservation"] != manifest["reservation"]
                or manifest["reservation"] != RESERVATION or manifest["operationScope"] != ["APPLY", "RECOVER"]):
            raise ValueError("Transition subject and manifest do not bind")
        read_registry(state, index)
    return dict(schema="BKL046_MARS_REVIEW_PACKAGE_INDEPENDENT_READBACK_V1", archiveSha256=ARCHIVE,
                subjectSha256=SUBJECT, entryManifestSha256=MANIFEST, reservation=RESERVATION,
                sourceMembersVerified=volume_counts, totalArchiveMembers=26,
                canonicalRecordsStable=True, canonicalLockedObservation=False,
                productionAttestationsIncluded=False, authorizesProduction=False)


def main():
    archive, h, o, state, output = map(Path, sys.argv[1:])
    report = verify(archive.read_bytes(), {"H":h, "O":o}, state)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, indent=2, sort_keys=True)
        f.write("\n")


if __name__ == "__main__":
    main()
