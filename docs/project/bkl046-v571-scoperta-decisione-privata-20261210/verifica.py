"""Discover a v571 distribution decision in its pinned private destination."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy


ROOT = Path(__file__).resolve().parent
READER = ROOT.parent / "BKL046-v571-Verifica-Decisione-20261210/verifica.py"
READER_PIN = "dc8d10ae78f5851165af9e5f55469fd0c947f5e18d06c89cd61619ea104f25d6"


def discover(api, draft, verify):
    repo = draft["destination"]["repository"]
    issue = re.compile(r"https://api\.github\.com/repos/" + re.escape(repo) + r"/issues/([1-9][0-9]*)")
    owner = verify["OWNER_ID"]
    schema = verify["SCHEMA"]
    valid, unresolved, seen = {}, set(), {}
    owner_comments = 0
    comments = api.pages(f"repos/{repo}/issues/comments")
    for comment in comments:
        if comment.get("author_association") != "OWNER" or comment.get("user", {}).get("id") != owner:
            continue
        url = issue.fullmatch(comment.get("issue_url", ""))
        identifier, body = comment.get("id"), comment.get("body")
        if not url or type(identifier) is not int or identifier <= 0 or not isinstance(body, str):
            raise ValueError("Malformed authenticated owner comment metadata")
        entry = (url[1], comment.get("updated_at"), sha256(body.encode()).hexdigest())
        if identifier in seen:
            if seen[identifier] != entry:
                raise ValueError("Owner comment changed during pagination")
            continue
        seen[identifier] = entry
        owner_comments += 1
        if schema not in body:
            continue
        issue_number = int(url[1])
        verify["check_issue"](api, repo, issue_number)
        try:
            record = verify["decision_from_comment"](comment, issue_number, identifier, draft)
        except ValueError:
            unresolved.add(identifier)
        else:
            valid[identifier] = record
    return {"commentsScanned": len(comments), "ownerCommentsScanned": owner_comments,
            "matching": [valid[key] for key in sorted(valid)], "unresolved": sorted(unresolved)}


def inspect(api, reader, draft, capsules, verify):
    destination = draft["destination"]
    access = reader["observe"](api, destination["repository"], destination["id"])
    if (access["ownerId"] != verify["OWNER_ID"] or
            reader["digest"](reader["pack"](access)) != destination["audienceSha256"]):
        raise ValueError("Private audience differs before decision discovery")
    first = discover(api, draft, verify)
    if len(first["matching"]) == 1 and not first["unresolved"]:
        match, = first["matching"]
        scope = (match["issue"], match["id"])
    else:
        scope = (None, None)
    evidence = verify["inspect"](api, reader, draft, capsules, *scope)
    second = discover(api, draft, verify)
    if (first["matching"], first["unresolved"]) != (second["matching"], second["unresolved"]):
        raise ValueError("Decision candidates changed during verification")
    if scope[0] is not None and evidence["ownerDecision"] != first["matching"][0]:
        raise ValueError("Direct decision readback differs")
    status = evidence["status"]
    if first["unresolved"] or len(first["matching"]) > 1:
        status = "OWNER_RECORD_REQUIRES_RESOLUTION"
    return {**evidence, "schema": "BKL046_V571_PRIVATE_DECISION_DISCOVERY_V1", "status": status,
            "privateIssueCommentsRead": second["commentsScanned"],
            "privateOwnerCommentsRead": second["ownerCommentsScanned"],
            "completeDecisions": len(second["matching"]),
            "unresolvedDecisions": len(second["unresolved"]),
            "discoveryRechecked": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("draft", "reader", "capsule_h", "capsule_k"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    if sha256(READER.read_bytes()).hexdigest() != READER_PIN:
        raise ValueError("Pinned decision verifier changed")
    verifier = runpy.run_path(str(READER))
    draft, reader = verifier["load_inputs"](args.draft, args.reader)
    result = inspect(reader["GitHub"](), reader, draft, (args.capsule_h, args.capsule_k), verifier)
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
