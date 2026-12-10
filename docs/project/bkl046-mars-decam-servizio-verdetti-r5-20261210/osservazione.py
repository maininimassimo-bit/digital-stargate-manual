"""Authenticate the reviewer policy in the same GitHub channel as DECam trust."""
from hashlib import sha256
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parent
PROOF = ROOT.parent / "BKL046-MARS-DECam-Prove-Pubbliche-R5-20261210/attestazione.py"
PROOF_PIN = "a33a32d0068185e126104df0b640ec7aec926281176f54588d12b39c4b7c72ec"
POLICY = re.compile(r"DSG BKL046 DECAM V4 REVIEW POLICY ([a-f0-9]{64})")


def review_policy(rules, comments):
    observed = set()
    for comment in comments:
        identity = comment.get("user", {})
        if (identity.get("id"), identity.get("type"), comment.get("issue_url")) != (
                rules["OWNER_ID"], "User", rules["ISSUE_URL"]):
            continue
        lines = comment["body"].splitlines()
        pins = [match[1] for line in lines if (match := POLICY.fullmatch(line))]
        if not pins:
            continue
        key = comment["id"]
        if (len(pins) != 1 or type(key) is not int or key <= 0 or
                comment.get("html_url") != f"{rules['PULL_URL']}#issuecomment-{key}" or
                lines.count("DSG BKL046 DECAM V4 TRUST " + rules["TRUST_SHA"]) != 1):
            raise ValueError("DECAM_REVIEW_POLICY_OWNER_COMMENT")
        observed.add(pins[0])
    if len(observed) > 1:
        raise ValueError("DECAM_REVIEW_POLICY_OWNER_CONFLICT")
    return next(iter(observed), None)


def observe(proof, rules, source, request):
    original = rules["owner_attestation"]
    policy = None

    def check(comments):
        nonlocal policy
        comments = tuple(comments)
        owner = original(comments)
        policy = review_policy(rules, comments)
        return owner

    result = source["observe"]({**rules, "owner_attestation": check}, request, lambda: proof(rules))
    return {**result, "reviewPolicySha256": policy}


def live():
    raw = PROOF.read_bytes()
    if sha256(raw).hexdigest() != PROOF_PIN:
        raise ValueError("DECAM_REVIEW_POLICY_PROOF_PIN")
    scope = {"__name__": "pinned_review_attestation", "__file__": str(PROOF)}
    exec(compile(raw, str(PROOF), "exec"), scope)
    rules, source = scope["rules_and_transport"]()
    return observe(scope["proof"], rules, source, source["transport"](rules))
