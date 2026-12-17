"""Review the exact v571 residual bytes without executing or exporting members."""
import ast
from collections import Counter
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
import sys
import zipfile

ZIP_PIN = "16276ed6372b09cec3f600cb0a0f77359b95c47c6367b42d98e0dd09d4d345fd"
PROVENANCE_PIN = "2ef6cbd0e00a3e4a7487360ae4c6b8406fc355f54ea9ea234c96fc3b1e30379c"
REMOTE_PIN = "f7b44459eeb6d6c4a6d7cce443ba3584ad277dc4d03f734a22d1ad0c57d89552"

PATTERNS = {
    "absoluteWindowsPaths": re.compile(r"(?:[a-zA-Z]:[\\/]|^\\\\(?:[\w.-]+)\\)"),
    "networkResourceReferences": re.compile(r"(?:https?|ftp)://", re.I),
    "privateKeyMarkers": re.compile(r"-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----"),
    "credentialLikeLiterals": re.compile(r"\b(?:ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|AKIA[A-Z0-9]{16})\b"),
    "thirdPartyMarkers": re.compile(r"\b(?:GaiaXPy|CC BY|BSD 3-Clause|ESA Gaia|DPAC|PyPI)\b", re.I),
}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(payload):
    return hashlib.sha256(payload).hexdigest()


def read_pinned(path, pin):
    raw = path.read_bytes()
    require(digest(raw) == pin, path.name)
    return json.loads(raw.decode("utf-8-sig"))


def strings(value):
    stack = [value]
    while stack:
        item = stack.pop()
        if isinstance(item, str):
            yield item
        elif isinstance(item, dict):
            stack.extend(item.keys())
            stack.extend(item.values())
        elif isinstance(item, list):
            stack.extend(item)


def features(raw, name):
    text = raw.decode("utf-8-sig")
    if name.endswith(".py"):
        parsed = ast.parse(text, filename="historical.py")
        values = [node.value for node in ast.walk(parsed)
                  if isinstance(node, ast.Constant) and isinstance(node.value, str)]
        meta = dict(format="Python AST", imports=sum(isinstance(node, (ast.Import, ast.ImportFrom))
                                                   for node in ast.walk(parsed)))
    else:
        doc = json.loads(text)
        values = list(strings(doc))
        meta = dict(format="JSON", topLevelType=type(doc).__name__)
    flags = {label: sum(regex.search(value) is not None for value in values) for label, regex in PATTERNS.items()}
    return dict(inspectedLiterals=len(values), matches=flags, **meta)


def main(capsule, provenance_file, remote_file, output):
    provenance = read_pinned(provenance_file, PROVENANCE_PIN)
    old_remote = read_pinned(remote_file, REMOTE_PIN)
    identities = {code for row in old_remote["queries"] for code in row["memberIds"]}
    by_id = {row["id"]: row for row in provenance["members"]}
    require(len(identities) == 15 and len(by_id) == 101, "HISTORICAL_INVENTORY")
    require(len({by_id[code]["sha256"] for code in identities}) == 14, "HISTORICAL_DEDUP")
    with capsule.open("rb") as stream:
        require(hashlib.file_digest(stream, "sha256").hexdigest() == ZIP_PIN, "CAPSULE_PIN")
    rows = []
    with zipfile.ZipFile(capsule) as outer:
        def retrieve(code):
            row = by_id[code]
            if row["parent"] is None:
                raw = outer.read(row["member"])
            else:
                with zipfile.ZipFile(BytesIO(retrieve(row["parent"]))) as nested:
                    raw = nested.read(row["member"])
            require(digest(raw) == row["sha256"], code)
            return raw

        for code in sorted(identities):
            known = by_id[code]
            if known["sourceClass"] == "MIXED_KNOWLEDGE_STREAM":
                with outer.open(known["member"]) as stream:
                    require(hashlib.file_digest(stream, "sha256").hexdigest() == known["sha256"], code)
                payload = None
                inspected = dict(contentScope="MIXED_STREAM_EXACT_BYTES_VERIFIED")
            else:
                payload = retrieve(code)
                if known["sourceClass"] == "PROJECT_CHAIN_VERIFIED_CONTENT_ORIGIN_REVIEW":
                    inspected = features(payload, known["member"])
                else:
                    inspected = dict(contentScope=known["sourceClass"])
            if payload is None:
                size = outer.getinfo(known["member"]).file_size
            else:
                size = len(payload)
            rows.append(dict(memberId=code, historicalClass=known["sourceClass"], sha256=known["sha256"],
                             bytes=size, parent=known["parent"], contentInspection=inspected))
    project = [row for row in rows if row["historicalClass"] == "PROJECT_CHAIN_VERIFIED_CONTENT_ORIGIN_REVIEW"]
    require(len(project) == 9 and len({row["sha256"] for row in project}) == 8, "PROJECT_CONTENT")
    report = dict(schema="BKL046_V571_RESIDUAL_CONTENT_INSPECTION_V1", exactCapsuleSha256=ZIP_PIN,
                  chargesOrNetworkCallsPerformed=False, fileUploadPerformed=False, publisherInvoked=False,
                  contentRightsApproved=False, fullRemoteRecoveryVerified=False,
                  residualUniqueContent=14, residualOccurrences=len(rows),
                  classes=dict(Counter(row["historicalClass"] for row in rows)), members=rows)
    with output.open("x", encoding="utf-8", newline="\n") as result:
        json.dump(report, result, sort_keys=True, indent=2)
        result.write("\n")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))