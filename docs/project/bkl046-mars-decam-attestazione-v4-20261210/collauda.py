"""Verify that unrelated or altered GitHub records cannot attest DECam trust."""

import base64
import json
from pathlib import Path
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from attestazione import (ISSUE_URL, OWNER_ID, PULL_ID, PULL_NUMBER, PULL_URL, REPOSITORY, REPOSITORY_ID,
                           SOURCE, TRUST_BLOB, TRUST_PATH, TRUST_SHA, check_pull, check_trust, owner_attestation)


def refuse(action, reason):
    try:
        action()
    except ValueError as exc:
        assert str(exc) == reason, exc
    else:
        raise AssertionError(reason)


def comment(pin=TRUST_SHA, author=OWNER_ID, issue=ISSUE_URL, body=None, id=1):
    return {"body": f"DSG BKL046 DECAM V4 TRUST {pin}" if body is None else body,
            "user":{"id":author,"type":"User"},
            "id":id,"issue_url":issue,"html_url":f"{PULL_URL}#issuecomment-{id}",
            "created_at":"2026-12-10T00:00:00Z","updated_at":"2026-12-10T00:00:00Z"}


def main():
    local = (SOURCE / "trust-candidato.json").read_bytes()
    commissioned = {"trust": json.loads(local), "trustSha256": TRUST_SHA, "selfProofsVerified": 5}
    published = {"type":"file","path":TRUST_PATH,"sha":TRUST_BLOB,"size":len(local),
                 "encoding":"base64","content":base64.b64encode(local).decode("ascii")}
    pull = {"id":PULL_ID,"number":PULL_NUMBER,
            "base":{"repo":{"id":REPOSITORY_ID,"full_name":REPOSITORY,"owner":{"id":OWNER_ID}}}}
    check_pull(pull)
    check_trust(published, local, commissioned)
    assert owner_attestation([comment()])["authorId"] == OWNER_ID
    assert owner_attestation([]) is None
    assert owner_attestation([comment(author=OWNER_ID+1)]) is None
    assert owner_attestation([comment(issue=ISSUE_URL+"1")]) is None
    assert owner_attestation([comment(body="> DSG BKL046 DECAM V4 TRUST "+TRUST_SHA)]) is None
    refuse(lambda: owner_attestation([comment(pin="0"*64)]), "DECAM_ATTESTATION_OWNER_PIN_MISMATCH")
    refuse(lambda: owner_attestation([comment(),comment(pin="0"*64,id=2)]), "DECAM_ATTESTATION_OWNER_PIN_MISMATCH")
    refuse(lambda: owner_attestation([comment(body=comment()["body"]+"\n"+comment()["body"])]),
           "DECAM_ATTESTATION_MULTIPLE_MARKERS")
    refuse(lambda: check_pull({**pull,"id":PULL_ID+1}), "DECAM_ATTESTATION_PULL_IDENTITY")
    refuse(lambda: check_trust({**published,"sha":"0"*40},local,commissioned), "DECAM_ATTESTATION_PUBLISHED_IDENTITY")
    refuse(lambda: check_trust(published,local+b" ",commissioned), "DECAM_ATTESTATION_TRUST_MISMATCH")
    print(json.dumps({"fixtureOnly":True,"positiveFixtureAccepted":True,"negativeCases":10,
                      "productionAttested":False,"admissionRequested":False}))


if __name__ == "__main__":
    main()
