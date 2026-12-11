"""Count Windows profile references in the pinned historical delivery without exporting text."""
import argparse
import ast
from collections import Counter
from hashlib import file_digest, sha256
from io import BytesIO
import json
from pathlib import Path
import re
from zipfile import ZipFile

CAPSULE = "16276ed6372b09cec3f600cb0a0f77359b95c47c6367b42d98e0dd09d4d345fd"
SCOPE = "a1b04118f9469deb6ed07f97398da1757de3df246f98aa2e8b600ae5601015fe"
RESIDUALS = "932675556ec8e041ac64a756e2b4b53de55972a0dc8cecf1504d5e656c4f718a"
PROVENANCE = "c8a50a718534c091a11a3b942c4a1b9b7fb531946ce572e5c6a4ae61d522f271"
PROFILE_PATH = re.compile(rb'(?<![a-z0-9_])[a-z]:[\\/]{1,16}users[\\/]{1,16}([^\\/":*?<>|\x00-\x1f]{1,96})[\\/]', re.I)
CLASSIFIED = {"massimomainini": "ownerProfile", "dsgsetup": "vmProfile",
              "public": "standardSharedProfile", "default": "standardSharedProfile",
              "default user": "standardSharedProfile", "all users": "standardSharedProfile"}
BLOCK = 2 ** 20
TAIL = 192


def verify(condition, error):
    if not condition:
        raise ValueError(error)


def read_pinned(file, digest):
    data = file.read_bytes()
    verify(sha256(data).hexdigest() == digest, f"Frozen input differs: {file.name}")
    return json.loads(data)


class ProfileCounts:
    def __init__(self):
        self.counts = Counter()
        self.unclassified = set()

    def count(self, data, cutoff, start=0):
        for match in PROFILE_PATH.finditer(data, start):
            if match.start() >= cutoff:
                break
            name = match[1].decode("utf-8", errors="replace").strip().casefold()
            label = CLASSIFIED.get(name, "unclassifiedProfile")
            self.counts[label] += 1
            if label == "unclassifiedProfile":
                self.unclassified.add(name)

    def result(self):
        return {"references": dict(self.counts), "unclassifiedDistinctProfiles": len(self.unclassified)}


def scan_range(stream, length, master, aggregate):
    local = ProfileCounts()
    part = sha256()
    tail = b""
    accepted_prefix = 0
    while length:
        chunk = stream.read(min(BLOCK, length))
        verify(bool(chunk), "Unexpected end of knowledge stream")
        length -= len(chunk)
        master.update(chunk)
        part.update(chunk)
        window = tail + chunk
        cutoff = len(window) if not length else max(0, len(window) - TAIL)
        local.count(window, cutoff, accepted_prefix)
        # Keep one byte of preceding context for the lookbehind, without
        # allowing a profile match to start at that already consumed byte.
        first = max(0, cutoff - 1)
        tail = window[first:]
        accepted_prefix = cutoff - first
    aggregate.counts.update(local.counts)
    aggregate.unclassified.update(local.unclassified)
    return part.hexdigest(), local.result()


def scan_master(archive, scope):
    master = sha256()
    embedded, outside = ProfileCounts(), ProfileCounts()
    rows = []
    member = "objects/Conoscenza-PixInsight-v1.146.json"
    verify(archive.getinfo(member).file_size == scope["knowledgeBytes"], "Knowledge extent differs")
    position = 0
    with archive.open(member) as stream:
        for row in scope["embeddedReports"]:
            verify(row["start"] >= position and row["endExclusive"] > row["start"], "Overlapping knowledge ranges")
            scan_range(stream, row["start"] - position, master, outside)
            pin, report = scan_range(stream, row["endExclusive"] - row["start"], master, embedded)
            verify(pin == row["sha256"], "Embedded report bytes differ")
            rows.append({"embeddedReportId": row["id"], "sha256": pin, **report})
            position = row["endExclusive"]
        scan_range(stream, scope["knowledgeBytes"] - position, master, outside)
        verify(not stream.read(1) and master.hexdigest() == scope["knowledgeSha256"], "Knowledge bytes differ")
    return {"embeddedReportsVerified": len(rows),
            "embeddedReportsWithProfileReferences": sum(bool(row["references"]) for row in rows),
            "embedded": embedded.result(), "outsideReports": outside.result(),
            "affectedReports": [row for row in rows if row["references"]]}


def project_members(archive, controls, provenance):
    known = {row["id"]: row for row in provenance["members"]}
    def read(member):
        if member["parent"] is None:
            data = archive.read(member["member"])
        else:
            with ZipFile(BytesIO(read(known[member["parent"]]))) as child:
                data = child.read(member["member"])
        verify(sha256(data).hexdigest() == member["sha256"], "Project member bytes differ")
        return data

    results = {}
    for row in controls["members"]:
        if row["historicalClass"] != "PROJECT_CHAIN_VERIFIED_CONTENT_ORIGIN_REVIEW":
            continue
        info = known[row["memberId"]]
        verify(info["sha256"] == row["sha256"], "Project member identities differ")
        if row["sha256"] not in results:
            raw = read(info)
            counts = ProfileCounts()
            if info["member"].endswith(".py"):
                parsed = ast.parse(raw.decode("utf-8-sig"), filename="archived-source.py")
                for node in ast.walk(parsed):
                    if isinstance(node, ast.Constant) and isinstance(node.value, str):
                        value = node.value.encode("utf-8")
                        counts.count(value, len(value))
            else:
                counts.count(raw, len(raw))
            results[row["sha256"]] = {"memberIds": [], **counts.result()}
        results[row["sha256"]]["memberIds"].append(row["memberId"])
    verify(len(results) == 8 and sum(len(item["memberIds"]) for item in results.values()) == 9,
           "Project residual coverage differs")
    return [{"sha256": pin, **row} for pin, row in results.items()]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("capsule", "scope", "residuals", "provenance", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    scope = read_pinned(args.scope, SCOPE)
    controls = read_pinned(args.residuals, RESIDUALS)
    source = read_pinned(args.provenance, PROVENANCE)
    with args.capsule.open("rb") as stream:
        verify(file_digest(stream, "sha256").hexdigest() == CAPSULE, "Capsule bytes differ")
        stream.seek(0)
        with ZipFile(stream) as archive:
            knowledge = scan_master(archive, scope)
            project = project_members(archive, controls, source)
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump({"schema": "BKL046_V571_WINDOWS_PROFILE_SCOPE_V1", "capsuleSha256": CAPSULE,
                   "scopeSha256": SCOPE, "knowledge": knowledge, "projectResiduals": project,
                   "rightsVerified": False, "rawProfileNamesExported": False, "uploaded": False},
                  out, indent=2, sort_keys=True, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
