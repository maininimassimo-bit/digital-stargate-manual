"""Verify and classify the four untransferred historical scripts without executing them."""

import argparse
import ast
from hashlib import file_digest, sha256
import json
from pathlib import Path, PureWindowsPath
import re
from zipfile import ZipFile


CAPSULE_SHA = "16276ed6372b09cec3f600cb0a0f77359b95c47c6367b42d98e0dd09d4d345fd"
SCOPE_SHA = "3fe2179e4a605f58d282f3b1f0008ceef4c04c45494111de8d22d2b331c7a2da"
MEMBERS = {"capsule/021", "capsule/022", "capsule/026", "capsule/027"}
WINDOWS = re.compile(r"(?:[a-z]:[\\/]|^\\\\[\w.-]+\\)", re.I)
NETWORK = re.compile(r"(?:https?|ftp)://", re.I)
VENDOR = re.compile(r"\b(?:GaiaXPy|CC BY|BSD 3-Clause|ESA Gaia|DPAC|PyPI)\b", re.I)


def pin(path, expected):
    with path.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError(f"Unexpected digest for {path.name}")


def path_class(literal):
    match = WINDOWS.search(literal)
    if not match:
        return None
    path = PureWindowsPath(literal[match.start():])
    if path.drive.startswith("\\\\"):
        return "network-share"
    if any(part.casefold() in {"users", "documents and settings"} for part in path.parts[1:]):
        return "profile-directory"
    return "local-volume"


def inspect(raw):
    tree = ast.parse(raw.decode("utf-8-sig"), filename="historical.py")
    docs = {id(node.body[0].value) for node in ast.walk(tree)
            if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
            and node.body and isinstance(node.body[0], ast.Expr)
            and isinstance(node.body[0].value, ast.Constant) and isinstance(node.body[0].value.value, str)}
    strings = [(node.value, id(node) in docs) for node in ast.walk(tree)
               if isinstance(node, ast.Constant) and isinstance(node.value, str)]
    paths = sorted(kind for literal, _ in strings if (kind := path_class(literal)))
    imports = sorted({alias.name.split(".")[0] for node in ast.walk(tree) if isinstance(node, ast.Import)
                      for alias in node.names} |
                     {node.module.split(".")[0] for node in ast.walk(tree)
                      if isinstance(node, ast.ImportFrom) and node.module and node.level == 0})
    return {"localPathClasses": paths, "networkUrlLiterals": sum(bool(NETWORK.search(s)) for s, _ in strings),
            "vendorMentionsInDocstrings": sum(doc and bool(VENDOR.search(s)) for s, doc in strings),
            "vendorMentionsInOtherLiterals": sum(not doc and bool(VENDOR.search(s)) for s, doc in strings),
            "maxLiteralCharacters": max(len(s) for s, _ in strings), "topLevelImports": imports}


def verify(scope, capsule):
    pin(scope, SCOPE_SHA)
    pin(capsule, CAPSULE_SHA)
    with ZipFile(scope) as archive:
        manifest = json.loads(archive.read("perimetro-locale.json"))
    if manifest["capsuleSha256"] != CAPSULE_SHA or len(manifest["topLevel"]) != 32:
        raise ValueError("Unexpected historical scope")
    by_id = {row["id"]: row for row in manifest["topLevel"] if row["id"] in MEMBERS}
    if set(by_id) != MEMBERS:
        raise ValueError("Missing selected members")
    rows = {}
    with ZipFile(capsule) as archive:
        for label, item in sorted(by_id.items()):
            raw = archive.read(item["member"])
            if len(raw) != item["bytes"] or sha256(raw).hexdigest() != item["sha256"]:
                raise ValueError(f"Historical script differs: {label}")
            rows[label] = {"sha256": item["sha256"], "bytes": len(raw), **inspect(raw)}
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scope", type=Path)
    parser.add_argument("first", type=Path)
    parser.add_argument("second", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    first, second = verify(args.scope, args.first), verify(args.scope, args.second)
    if first != second:
        raise ValueError("Historical replicas differ")
    result = {"schema": "BKL046_V571_SCRIPT_DISTRIBUTION_FACTS_V1", "capsuleSha256": CAPSULE_SHA,
              "classifiedScripts": first, "matchingCapsuleSources": 2, "historicalScriptsExecuted": False,
              "publisherInvoked": False, "artifactUploadPerformed": False, "contentRightsApproved": False}
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(result, indent=2, sort_keys=True)+"\n")


if __name__ == "__main__":
    main()
