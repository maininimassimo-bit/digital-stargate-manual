"""Verify the DECam V4 trust attestation against authenticated GitHub records."""

import base64
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys


REPOSITORY = "maininimassimo-bit/digital-stargate-manual"
REPOSITORY_ID = 1299488083
OWNER_ID = 304545711
PULL_NUMBER = 659
PULL_ID = 5592595238
TRUST_SHA = "fb77a6a007f3f49f12832c0d36aec1c01fc5c2e852b8373f0cddb59a4b313906"
TRUST_COMMIT = "55a47ac63f0ed67fa018fc40fdaf122a2b0f00fb"
TRUST_BLOB = "871c7d47dce00b17be5e0315087582dd73c56615"
TRUST_PATH = "docs/project/bkl046-mars-decam-identita-v4-20261210/trust-candidato.json"
MARKER = re.compile(r"DSG BKL046 DECAM V4 TRUST ([a-f0-9]{64})")
API = f"repos/{REPOSITORY}"
ISSUE_URL = f"https://api.github.com/{API}/issues/{PULL_NUMBER}"
PULL_URL = f"https://github.com/{REPOSITORY}/pull/{PULL_NUMBER}"
NODE = Path("C:/Program Files/DSG-MARS-v12-Signer/node.exe")
NODE_SHA = "b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484"
SOURCE = Path(__file__).resolve().parents[1] / "BKL046-MARS-DECam-Identita-V4-20261210"
INSTALLED = Path("C:/ProgramData/DSG-DECam-V4")


def canonical(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def require(condition, failure):
    if not condition:
        raise ValueError(failure)


def check_pull(pull):
    repo = pull["base"]["repo"]
    require(pull["id"] == PULL_ID and pull["number"] == PULL_NUMBER
            and repo["id"] == REPOSITORY_ID and repo["full_name"] == REPOSITORY
            and repo["owner"]["id"] == OWNER_ID, "DECAM_ATTESTATION_PULL_IDENTITY")


def check_trust(published, local, commissioned):
    require(published["type"] == "file" and published["path"] == TRUST_PATH
            and published["encoding"] == "base64" and published["sha"] == TRUST_BLOB,
            "DECAM_ATTESTATION_PUBLISHED_IDENTITY")
    remote = base64.b64decode("".join(published["content"].split()), validate=True)
    require(remote == local == canonical(commissioned["trust"]) and len(remote) == published["size"]
            and sha256(remote).hexdigest() == commissioned["trustSha256"] == TRUST_SHA
            and commissioned["selfProofsVerified"] == 5, "DECAM_ATTESTATION_TRUST_MISMATCH")


def owner_attestation(comments):
    matches = []
    for comment in comments:
        if (comment["user"]["id"] != OWNER_ID or comment["user"]["type"] != "User"
                or comment["issue_url"] != ISSUE_URL):
            continue
        values = [match[1] for line in comment["body"].splitlines()
                  if (match := MARKER.fullmatch(line)) is not None]
        if values:
            require(type(comment["id"]) is int and comment["id"] > 0
                    and comment["html_url"] == f"{PULL_URL}#issuecomment-{comment['id']}",
                    "DECAM_ATTESTATION_COMMENT_IDENTITY")
            require(len(values) == 1, "DECAM_ATTESTATION_MULTIPLE_MARKERS")
            matches.append((comment, values[0]))
    if not matches:
        return None
    require({value for _, value in matches} == {TRUST_SHA}, "DECAM_ATTESTATION_OWNER_PIN_MISMATCH")
    comment, _ = max(matches, key=lambda item: (item[0]["created_at"], item[0]["id"]))
    return {"id": comment["id"], "url": comment["html_url"], "authorId": OWNER_ID,
            "createdAt": comment["created_at"], "updatedAt": comment["updated_at"]}


def run_json(args):
    process = subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
    require(process.returncode == 0, "DECAM_ATTESTATION_SOURCE_UNAVAILABLE")
    return json.loads(process.stdout)


def live(gh):
    require(gh.is_absolute() and gh.is_file(), "DECAM_ATTESTATION_GH_PATH")
    require(sha256(NODE.read_bytes()).hexdigest() == NODE_SHA, "DECAM_ATTESTATION_NODE_PIN")
    pull = run_json([gh, "api", f"{API}/pulls/{PULL_NUMBER}"])
    check_pull(pull)
    published = run_json([gh, "api", f"{API}/contents/{TRUST_PATH}?ref={TRUST_COMMIT}"])
    commissioned = run_json([NODE, SOURCE / "verifica.cjs", INSTALLED])
    check_trust(published, (SOURCE / "trust-candidato.json").read_bytes(), commissioned)
    pages = run_json([gh, "api", f"{API}/issues/{PULL_NUMBER}/comments?per_page=100", "--paginate", "--slurp"])
    comment = owner_attestation(row for page in pages for row in page)
    return {"schema": "BKL046_DECAM_V4_GITHUB_TRUST_OBSERVATION_V1",
            "repositoryId": REPOSITORY_ID, "pullId": PULL_ID, "trustSha256": TRUST_SHA,
            "commit": TRUST_COMMIT, "gitBlob": TRUST_BLOB, "localAndPublishedTrustMatch": True,
            "selfProofsVerified": commissioned["selfProofsVerified"], "ownerComment": comment,
            "status": "ATTESTED" if comment else "PENDING_OWNER_ATTESTATION",
            "admissionRequested": False}


if __name__ == "__main__":
    require(len(sys.argv) == 2, "DECAM_ATTESTATION_ARGUMENTS")
    print(json.dumps(live(Path(sys.argv[1])), indent=2, sort_keys=True))
