import argparse
import hashlib
import io
import json
from pathlib import Path, PureWindowsPath
import zipfile

CANONICAL = PureWindowsPath(r"K:\DigitalStarGate\pixinsight-coordination-20261114-r1")
CURRENT_SHA = "da446f4272522fd192f6de3dab61fb63b22a0f4f8491772ae4475ca0cb2518dd"
MEMBERS = {"coordinator.py", "original-parent-adapter.cjs"}
SCOPE = "VERSIONED_COMMON_GUARDIAN"
IDENTITY_PROTOCOL = "DSG_PARENT_IDENTITY_FD3_V2"


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_pinned(path, expected, reason):
    data = path.read_bytes()
    check(sha(data) == expected.lower(), reason)
    return data


def verify(root, archive):
    current = json.loads(read_pinned(root / "CURRENT.json", CURRENT_SHA, "CURRENT_PIN"))
    check(current["root"] == str(CANONICAL)
          and current["sharedState"] == str(CANONICAL / "state")
          and current["manifest"] == str(CANONICAL / "MANIFEST-R4.json"),
          "CURRENT_CANONICAL_PATHS")
    check(current["scope"] == SCOPE and current["identityProtocol"] == IDENTITY_PROTOCOL
          and current["newScientificPlanBindingRequired"] is True,
          "CURRENT_SCOPE")
    digest = current["reviewedGuardianSha256"]
    reviewers = {}
    check(set(current["reviews"]) == {"ARB-R4.md", "RQ-R4.md"}, "REVIEW_INDEX")
    for role in ("ARB", "RQ"):
        name = f"{role}-R4.md"
        pin = current["reviews"][name]
        check(pin["path"] == str(CANONICAL / name) and pin["result"] == "APPROVED",
              f"{role}_REFERENCE")
        record = json.loads(read_pinned(root / name, pin["sha256"], f"{role}_PIN"))
        check(record["role"] == role and record["decision"] == "APPROVED"
              and record["scope"] == SCOPE and record["subjectSha256"] == digest
              and record["identityProtocol"] == IDENTITY_PROTOCOL
              and record["entry"] == "--guardian --identity-v2"
              and record["scientificAdmission"] is False, f"{role}_SCOPE")
        reviewers[role] = record["reviewer"]
    check(len(set(reviewers.values())) == 2, "REVIEWERS_DISTINCT")

    package = read_pinned(archive, digest, "REVIEWED_ARCHIVE_PIN")
    with zipfile.ZipFile(io.BytesIO(package)) as reviewed:
        descriptor = json.loads(reviewed.read("review-subject.json"))
        members = descriptor["members"]
        entries = reviewed.namelist()
        check(len(entries) == len(members) + 1
              and set(entries) == {*members, "review-subject.json"}, "ARCHIVE_MEMBERS")
        for name, expected in members.items():
            check(sha(reviewed.read(name)) == expected, f"ARCHIVE_MEMBER_PIN:{name}")

    manifest = json.loads(read_pinned(root / "MANIFEST-R4.json",
                                      current["manifestSha256"], "MANIFEST_PIN"))
    rows = {PureWindowsPath(row["Path"]).name: row for row in manifest}
    check(len(manifest) == len(rows) and set(rows) == MEMBERS, "MANIFEST_MEMBERS")
    verified = {}
    for name in sorted(MEMBERS):
        row = rows[name]
        expected = members[f"common/{name}"]
        check(row["Path"] == str(CANONICAL / name) and row["Hash"].lower() == expected,
              f"MANIFEST_ARCHIVE_LINK:{name}")
        read_pinned(root / name, expected, f"INSTALLED_MEMBER_PIN:{name}")
        verified[name] = expected

    return {
        "canonicalCurrentSha256": CURRENT_SHA,
        "installedManifestSha256": current["manifestSha256"],
        "reviewedArchiveSha256": digest,
        "verifiedArchiveMembers": len(members),
        "verifiedInstalledMembers": verified,
        "reviewers": reviewers,
        "scope": SCOPE,
        "scientificAdmission": False,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("archive", type=Path)
    options = parser.parse_args()
    print(json.dumps(verify(options.root, options.archive), indent=2))
