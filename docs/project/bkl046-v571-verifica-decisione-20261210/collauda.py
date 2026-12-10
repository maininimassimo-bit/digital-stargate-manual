"""Reproduce the decision boundaries using isolated capsule and GitHub fixtures."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
from zipfile import ZipFile


code = runpy.run_path(str(Path(__file__).with_name("verifica.py")))
OWNER = code["OWNER_ID"]
REPO = "example/private-fixture"
URL = f"https://api.github.com/repos/{REPO}"
ISSUE, COMMENT = 7, 42


def pack(value):
    return json.dumps(value, sort_keys=True).encode("utf-8")


def digest(value):
    return sha256(value).hexdigest()


class Fixture:
    def __init__(self, comment):
        self.comments = iter([comment, deepcopy(comment)])
        self.access = iter([{"ownerId": OWNER}, {"ownerId": OWNER}])

    def get(self, endpoint):
        if endpoint == f"repos/{REPO}/issues/{ISSUE}":
            return {"number": ISSUE, "repository_url": URL}
        assert endpoint == f"repos/{REPO}/issues/comments/{COMMENT}"
        return next(self.comments)

    def pages(self, endpoint):
        assert endpoint == f"repos/{REPO}/releases"
        return []


def main(folder):
    paths = [folder / leaf for leaf in ("h.zip", "k.zip")]
    knowledge = b'{"fixture":true}'
    with ZipFile(paths[0], "x") as archive:
        archive.writestr("objects/k.json", knowledge)
    capsule = paths[0].read_bytes()
    paths[1].write_bytes(capsule)
    draft = {
        "subject": {"capsule": {"file": "fixture.zip", "bytes": len(capsule), "sha256": digest(capsule)},
                    "knowledge": {"file": "k.json", "bytes": len(knowledge), "sha256": digest(knowledge)},
                    "reviewedScopeSha256": "a" * 64},
        "destination": {"repository": REPO, "id": 2, "visibility": "private",
                        "audienceSha256": digest(pack({"ownerId": OWNER}))},
    }
    ref = [{"reference": "fixture", "coverage": "fixture subject"}]
    decision = {"schema": code["SCHEMA"], "subject": draft["subject"], "destination": draft["destination"],
                "approved": True, "purpose": "Fixture", "useRestrictions": "Fixture",
                "mixedContentEvidence": ref, "localIdentifiersEvidence": ref, "ifScopeChanges": "HOLD"}

    def comment(value):
        return {"id": COMMENT, "issue_url": f"{URL}/issues/{ISSUE}",
                "author_association": "OWNER", "user": {"id": OWNER}, "updated_at": "2026-01-01T00:00:00Z",
                "body": "```json\n" + json.dumps(value) + "\n```"}

    def inspect(api, obs_paths=paths, has_comment=True):
        reader = {"digest": digest, "pack": pack, "observe": lambda api, *_: next(api.access)}
        return code["inspect"](api, reader, draft, obs_paths, ISSUE if has_comment else None,
                               COMMENT if has_comment else None)

    def rejected(expected, api, obs_paths=paths):
        try:
            inspect(api, obs_paths)
        except ValueError as error:
            if str(error) != expected:
                raise
        else:
            raise AssertionError(f"Accepted {expected}")
        return expected

    original = comment(decision)
    positive = inspect(Fixture(original))
    absent = inspect(Fixture(original), has_comment=False)
    assert positive["status"] == "OWNER_EVIDENCE_REFERENCES_READY"
    assert absent["status"] == "AWAITING_OWNER_DECISION"
    assert not positive["uploadAuthorized"] and not positive["contentRightsVerified"]
    checks = [
        rejected("COMMENT_AUTHORITY", Fixture(dict(original, author_association="COLLABORATOR"))),
        rejected("COMMENT_AUTHORITY", Fixture(dict(original, issue_url=f"{URL}/issues/99"))),
        rejected("DECISION_SCOPE", Fixture(comment(dict(decision, destination=dict(
            draft["destination"], id=77))))),
        rejected("DECISION_INCOMPLETE", Fixture(comment(dict(decision, approved=1)))),
        rejected("DECISION_INCOMPLETE", Fixture(comment(dict(decision, mixedContentEvidence=[])))),
        rejected("DECISION_BLOCK_REQUIRED", Fixture(dict(original, body="> " + original["body"]))),
        rejected("TWO_DISTINCT_CAPSULE_PATHS", Fixture(original), [paths[0], paths[0]]),
    ]
    changed = Fixture(original)
    changed.comments = iter([original, comment(dict(decision, purpose="Changed fixture"))])
    checks.append(rejected("DECISION_CHANGED_DURING_READ", changed))
    changed = Fixture(original)
    changed.access = iter([{"ownerId": OWNER}, {"ownerId": OWNER, "collaborators": [44]}])
    checks.append(rejected("AUDIENCE_CHANGED_DURING_READ", changed))
    duplicate = original["body"].replace('{"schema":', '{"approved": false, "schema":')
    checks.append(rejected("DUPLICATE_DECISION_KEY", Fixture(dict(original, body=duplicate))))
    paths[1].write_bytes(capsule[:-1] + bytes([capsule[-1] ^ 1]))
    checks.append(rejected("CAPSULE_PIN", Fixture(original)))
    print(json.dumps({"synthetic": True, "positive": [positive["status"], absent["status"]],
                      "rejected": checks, "uploadAuthorized": False}, indent=2))


if __name__ == "__main__":
    with TemporaryDirectory() as work:
        main(Path(work))
