"""Verify discovery boundaries using in-memory decision examples."""

import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
discovery = runpy.run_path(str(ROOT / "verifica.py"))
policy = runpy.run_path(str(discovery["READER"]))
REPO = "example/private-fixture"
URL = f"https://api.github.com/repos/{REPO}"
OWNER = policy["OWNER_ID"]
SUBJECT = {"capsule": {"sha256": "1" * 64}}
DESTINATION = {"repository": REPO, "id": 13, "visibility": "private", "audienceSha256": "2" * 64}


class Fixture:
    def __init__(self, comments):
        self.comments = comments

    def get(self, endpoint):
        assert endpoint == f"repos/{REPO}/issues/7"
        return {"number": 7, "repository_url": URL}

    def pages(self, endpoint):
        assert endpoint == f"repos/{REPO}/issues/comments"
        return self.comments


def comment(identifier, **change):
    refs = [{"reference": "fixture", "coverage": "test material"}]
    record = {"schema": policy["SCHEMA"], "subject": SUBJECT, "destination": DESTINATION,
              "approved": True, "purpose": "test", "useRestrictions": "test",
              "mixedContentEvidence": refs, "localIdentifiersEvidence": refs, "ifScopeChanges": "HOLD"}
    record.update(change)
    return {"id": identifier, "issue_url": f"{URL}/issues/7", "user": {"id": OWNER},
            "author_association": "OWNER", "updated_at": "2026-01-01T00:00:00Z",
            "body": "```json\n" + json.dumps(record) + "\n```"}


def inspect(comments):
    return discovery["discover"](Fixture(comments), {"subject": SUBJECT, "destination": DESTINATION}, policy)


def main():
    exact = comment(44)
    positive = inspect([exact, exact, dict(comment(21), author_association="COLLABORATOR")])
    assert [row["id"] for row in positive["matching"]] == [44]
    assert positive["ownerCommentsScanned"] == 1
    wrong = inspect([comment(46, subject={}), comment(47, approved=False)])
    assert wrong["matching"] == [] and wrong["unresolved"] == [46, 47]
    assert len(inspect([exact, comment(45)])["matching"]) == 2
    try:
        inspect([exact, comment(44, purpose="changed")])
    except ValueError as error:
        assert str(error) == "Owner comment changed during pagination"
    else:
        raise AssertionError("Inconsistent duplicate was accepted")
    print(json.dumps({"fixtureOnly": True, "verified": [
        "exact owner decision", "duplicate unchanged", "non-owner excluded", "wrong subject unresolved",
        "denial unresolved", "multiple candidates exposed", "inconsistent duplicate rejected"]}, indent=2))


if __name__ == "__main__":
    main()
