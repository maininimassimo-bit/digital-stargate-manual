"""Exercise owner, pagination and GitHub identity handling with synthetic responses."""
from base64 import b64encode
from copy import deepcopy
import json
from pathlib import Path
import runpy


API = runpy.run_path(str(Path(__file__).with_name("attestazione-servizio.py")))
RULES = API["contract"]()
REPO = RULES["REPOSITORY"]
PULL = "/" + RULES["API"] + "/pulls/659"
CONTENTS = "/" + RULES["API"] + "/contents/"
COMMENTS = "/" + RULES["API"] + "/issues/659/comments?per_page=100&page="
PIN = RULES["TRUST_SHA"]
TIME = "2026-12-10T00:00:00Z"


def owner_row(key=42, author=None, pin=PIN):
    return {"id": key, "user": {"id": RULES["OWNER_ID"] if author is None else author, "type": "User"},
            "issue_url": RULES["ISSUE_URL"], "html_url": RULES["PULL_URL"] + f"#issuecomment-{key}",
            "created_at": TIME, "updated_at": TIME, "body": "DSG BKL046 DECAM V4 TRUST " + pin}


def observe(rows, *, mutation=False, coverage=True, private=False, wrong_blob=False):
    local = (RULES["SOURCE"] / "trust-candidato.json").read_bytes()
    remote = {"type": "file", "path": RULES["TRUST_PATH"], "encoding": "base64",
              "sha": "0"*40 if wrong_blob else RULES["TRUST_BLOB"],
              "content": b64encode(local).decode(), "size": len(local)}
    pull = {"id": RULES["PULL_ID"], "number": RULES["PULL_NUMBER"], "comments": len(rows),
            "updated_at": TIME, "base": {"repo": {"id": RULES["REPOSITORY_ID"], "full_name": REPO,
                                                 "owner": {"id": RULES["OWNER_ID"]}, "private": private}}}
    pulls = 0

    def request(url):
        nonlocal pulls
        if url == PULL:
            pulls += 1
            return {**pull, "comments": len(rows) + int(mutation and pulls > 1)}
        if url.startswith(CONTENTS):
            assert url == CONTENTS + RULES["TRUST_PATH"] + "?ref=" + RULES["TRUST_COMMIT"]
            return remote
        assert url.startswith(COMMENTS)
        number = int(url.removeprefix(COMMENTS))
        return rows[(number-1)*100:number*100] if coverage else []

    proof = lambda: {"trust": json.loads(local), "trustSha256": PIN, "selfProofsVerified": 5}
    return API["observe"](RULES, request, proof)


def refuse(run, label):
    try:
        run()
    except ValueError as error:
        assert str(error) == label, str(error)
    else:
        raise AssertionError(label)


if __name__ == "__main__":
    row = owner_row()
    other = owner_row(key=11, author=12)
    assert observe([other])["status"] == "PENDING_OWNER_ATTESTATION"
    checked = observe([owner_row(key=n+100, author=12) for n in range(100)] + [row])
    assert checked["status"] == "ATTESTED" and checked["ownerComment"]["id"] == row["id"]
    detached = deepcopy(row)
    detached["issue_url"] = RULES["ISSUE_URL"] + "0"
    assert observe([detached])["status"] == "PENDING_OWNER_ATTESTATION"
    refuse(lambda: observe([row,row]), "DECAM_SERVICE_TRUST_COMMENT_ID")
    refuse(lambda: observe([row], mutation=True), "DECAM_SERVICE_TRUST_PULL_DRIFT")
    refuse(lambda: observe([row], coverage=False), "DECAM_SERVICE_TRUST_COMMENT_COVERAGE")
    refuse(lambda: observe([row], private=True), "DECAM_SERVICE_TRUST_VISIBILITY")
    refuse(lambda: observe([row], wrong_blob=True), "DECAM_ATTESTATION_PUBLISHED_IDENTITY")
    refuse(lambda: observe([row,owner_row(key=43,pin="a"*64)]), "DECAM_ATTESTATION_OWNER_PIN_MISMATCH")
    request = API["transport"](RULES)
    refuse(lambda: request("https://example.invalid"), "DECAM_SERVICE_TRUST_RESOURCE")
    refuse(lambda: API["RefuseRedirect"]().redirect_request(), "DECAM_SERVICE_TRUST_REDIRECT")
    print(json.dumps(dict(ownerOnSecondPageVerified=True, unknownAuthorIgnored=True, wrongPullIgnored=True,
                          duplicateCommentRefused=True, movingPullRefused=True, partialCommentsRefused=True,
                          privateRepositoryRefused=True, replacedBlobRefused=True, conflictingOwnerPinRefused=True,
                          redirectRefused=True, unexpectedUrlRefused=True, syntheticOwnerAttestation=True,
                          admissionRequested=False, pixInsightStarted=False),indent=2))