"""Verify an attributable v571 decision and current GitHub delivery inputs."""

import argparse
from hashlib import file_digest, sha256
import json
from pathlib import Path
import re
import runpy
from zipfile import ZipFile


OWNER_ID = 304545711
DRAFT_PIN = "7a0c26bc0f9672ddd616de71a0b6979d0391e70563b9580455411cef22e1e234"
READER_PIN = "1bd3ce66050110e66615d8e16e26817ea478be39ca700b4c65c87111bec470b8"
SCHEMA = "BKL046_V571_DISTRIBUTION_DECISION_V1"
DECISION_FIELDS = {
    "schema", "subject", "destination", "approved", "purpose", "useRestrictions",
    "mixedContentEvidence", "localIdentifiersEvidence", "ifScopeChanges",
}


def fail_if(condition, reason):
    if condition:
        raise ValueError(reason)


def unique(pairs):
    value = {}
    for key, leaf in pairs:
        fail_if(key in value, "DUPLICATE_DECISION_KEY")
        value[key] = leaf
    return value


def digest_file(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def load_inputs(draft_path, reader_path):
    fail_if(digest_file(draft_path) != DRAFT_PIN, "DRAFT_PIN")
    fail_if(digest_file(reader_path) != READER_PIN, "READER_PIN")
    with ZipFile(draft_path) as bundle:
        draft = json.loads(bundle.read("decisione-da-completare.json"), object_pairs_hook=unique)
    fail_if(draft["schema"] != "BKL046_V571_DISTRIBUTION_DECISION_DRAFT_V1"
            or draft["ownerDecisionRecorded"] is not False or draft["uploadAuthorized"] is not False,
            "DRAFT_SCOPE")
    return draft, runpy.run_path(str(reader_path))


def binds(expected, actual):
    return json.dumps(expected, sort_keys=True, allow_nan=False) == json.dumps(
        actual, sort_keys=True, allow_nan=False
    )


def text(value):
    return isinstance(value, str) and 0 < len(value.strip()) <= 4000


def evidence(value):
    return (isinstance(value, list) and 0 < len(value) <= 24
            and all(isinstance(item, dict) and set(item) == {"reference", "coverage"}
                    and all(text(leaf) for leaf in item.values()) for item in value))


def decision_from_comment(comment, number, comment_id, draft):
    issue = f"https://api.github.com/repos/{draft['destination']['repository']}/issues/{number}"
    fail_if(comment.get("id") != comment_id or comment.get("issue_url") != issue
            or comment.get("author_association") != "OWNER" or comment.get("user", {}).get("id") != OWNER_ID,
            "COMMENT_AUTHORITY")
    body = comment.get("body")
    fail_if(not isinstance(body, str) or len(body) > 40000, "COMMENT_BODY")
    block = re.fullmatch(r"\s*```json\s*\n(.*?)\n```\s*", body, re.DOTALL)
    fail_if(block is None, "DECISION_BLOCK_REQUIRED")
    record = json.loads(block[1], object_pairs_hook=unique)
    fail_if(not isinstance(record, dict) or set(record) != DECISION_FIELDS
            or record["schema"] != SCHEMA, "DECISION_SCHEMA")
    subject = draft["subject"]
    destination = {key: draft["destination"][key]
                   for key in ("repository", "id", "visibility", "audienceSha256")}
    fail_if(not binds(record["subject"], subject) or not binds(record["destination"], destination),
            "DECISION_SCOPE")
    fail_if(record["approved"] is not True or record["ifScopeChanges"] != "HOLD"
            or not text(record["purpose"]) or not text(record["useRestrictions"])
            or not evidence(record["mixedContentEvidence"])
            or not evidence(record["localIdentifiersEvidence"]), "DECISION_INCOMPLETE")
    fail_if(not text(comment.get("updated_at")), "COMMENT_TIMESTAMP")
    return {"id": comment_id, "issue": number, "updatedAt": comment["updated_at"],
            "bodySha256": sha256(body.encode("utf-8")).hexdigest()}


def check_issue(api, repo, number):
    issue = api.get(f"repos/{repo}/issues/{number}")
    fail_if(issue["number"] != number or issue["repository_url"] != f"https://api.github.com/repos/{repo}"
            or "pull_request" in issue, "ISSUE_IDENTITY")


def check_capsules(paths, draft):
    facts = draft["subject"]
    outer, inner = facts["capsule"], facts["knowledge"]
    fail_if(len({path.resolve() for path in paths}) != 2, "TWO_DISTINCT_CAPSULE_PATHS")
    for path in paths:
        with path.open("rb") as stream:
            fail_if(path.stat().st_size != outer["bytes"]
                    or file_digest(stream, "sha256").hexdigest() != outer["sha256"], "CAPSULE_PIN")
            stream.seek(0)
            with ZipFile(stream) as archive:
                member = "objects/" + inner["file"]
                fail_if(archive.namelist().count(member) != 1
                        or archive.getinfo(member).file_size != inner["bytes"], "KNOWLEDGE_MEMBER")
                with archive.open(member) as source:
                    fail_if(file_digest(source, "sha256").hexdigest() != inner["sha256"], "KNOWLEDGE_PIN")


def inspect(api, reader, draft, paths, number, comment_id):
    dest = draft["destination"]
    repo, repo_id = dest["repository"], dest["id"]
    endpoint = f"repos/{repo}/issues/comments/{comment_id}"

    def audience():
        access = reader["observe"](api, repo, repo_id)
        fail_if(access["ownerId"] != OWNER_ID, "DESTINATION_OWNER")
        return reader["digest"](reader["pack"](access))

    before = audience()
    fail_if(before != dest["audienceSha256"], "AUDIENCE_SCOPE_CHANGED")
    owner = None
    if comment_id is not None:
        check_issue(api, repo, number)
        owner = decision_from_comment(api.get(endpoint), number, comment_id, draft)
    check_capsules(paths, draft)
    assets = [(release["id"], item["id"]) for release in api.pages(f"repos/{repo}/releases")
              for item in release["assets"] if item["name"] == draft["subject"]["capsule"]["file"]]
    fail_if(before != audience(), "AUDIENCE_CHANGED_DURING_READ")
    if owner is not None:
        check_issue(api, repo, number)
        after = decision_from_comment(api.get(endpoint), number, comment_id, draft)
        fail_if(not binds(owner, after), "DECISION_CHANGED_DURING_READ")

    return {"schema": "BKL046_V571_DECISION_OBSERVATION_V1", "subject": draft["subject"],
            "privateAudienceMatchedTwice": True, "ownerDecision": owner,
            "matchingAssetCount": len(assets), "capsuleCopiesVerified": 2, "contentRightsVerified": False,
            "uploadAuthorized": False, "uploaded": False, "publisherInvoked": False,
            "status": "AWAITING_OWNER_DECISION" if owner is None else "OWNER_EVIDENCE_REFERENCES_READY"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("draft", "reader", "capsule_h", "capsule_k"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--issue", type=int)
    parser.add_argument("--comment", type=int)
    args = parser.parse_args()
    fail_if((args.comment is None) != (args.issue is None)
            or args.comment is not None and min(args.comment, args.issue) <= 0, "SCOPED_COMMENT_REQUIRED")
    draft, reader = load_inputs(args.draft, args.reader)
    result = inspect(reader["GitHub"](), reader, draft, (args.capsule_h, args.capsule_k),
                     args.issue, args.comment)
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
