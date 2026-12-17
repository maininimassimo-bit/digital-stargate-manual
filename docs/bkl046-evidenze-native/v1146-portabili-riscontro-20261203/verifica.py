"""Reconcile public portable JSON copies with their locally held originals."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
from zipfile import ZipFile


MANIFEST_SHA = "c9cb97bf2cb576db67dfab10d32792ae367d3f66468ff8e3ea4f3f3e72d1fcb5"
ORDINALS = (292, 293, 299, 300)
ABSOLUTE_WINDOWS = re.compile(r"(?:[A-Za-z]:[\\/]|\\\\[^\\\s]+\\)")


def digest(raw):
    return sha256(raw).hexdigest()


def differences(original, portable):
    if type(original) is not type(portable):
        yield "changedType"
    elif isinstance(original, dict):
        if original.keys() != portable.keys():
            yield "changedKeySet"
        for key in original.keys() & portable.keys():
            yield from differences(original[key], portable[key])
    elif isinstance(original, list):
        if len(original) != len(portable):
            yield "changedArrayLength"
        for left, right in zip(original, portable):
            yield from differences(left, right)
    elif original != portable:
        if isinstance(original, str):
            if ABSOLUTE_WINDOWS.search(original) and not ABSOLUTE_WINDOWS.search(portable):
                yield "absolutePathStringRemoved"
            else:
                yield "otherStringChanged"
        else:
            yield "scalarChanged"


def analyze(custody, remote):
    manifest_raw = (custody / "manifest.json").read_bytes()
    if digest(manifest_raw) != MANIFEST_SHA:
        raise ValueError("Unexpected original-report manifest")
    manifest = json.loads(manifest_raw)
    pinned = {row["ordinal"]: row for row in manifest["reports"]
              if row["category"] == "public-portable-copy-present"}
    observations = {row["ordinal"]: row for row in json.loads((remote / "riletture.json").read_bytes())}
    if set(pinned) != set(ORDINALS) or pinned.keys() != observations.keys():
        raise ValueError("Portable report list differs")
    results = []
    with ZipFile(custody / "BKL046-v1146-36-originali-residui.zip") as archive:
        for ordinal in ORDINALS:
            item, observation = pinned[ordinal], observations[ordinal]
            original = archive.read(item["member"])
            portable = (remote / f"{ordinal}.json").read_bytes()
            remote_hashes = observation["remoteSha256"]
            if (len(original) != item["bytes"] or digest(original) != item["sha256"]
                    or digest(portable) != remote_hashes["past"]
                    or observation["path"] not in item["indexedPortablePathsStillPresent"]):
                raise ValueError("Unexpected report bytes or path")
            changes = Counter(differences(json.loads(original), json.loads(portable)))
            results.append({
                "ordinal": ordinal, "publishedPath": observation["path"],
                "remoteSha256": remote_hashes, "exactOriginal": digest(original) == digest(portable),
                "differenceCounts": dict(changes),
            })
    return {"schema": "BKL046_V1146_PORTABLE_BYTE_AND_STRUCTURE_AUDIT_V1",
            "manifestSha256": MANIFEST_SHA, "coverageHead": manifest["coverageHead"],
            "results": results, "completeGitHubTransfer": False, "scientificClosures": 0}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for label in ("custody", "remote", "output"):
        parser.add_argument(label, type=Path)
    args = parser.parse_args()
    result = analyze(args.custody, args.remote)
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")
