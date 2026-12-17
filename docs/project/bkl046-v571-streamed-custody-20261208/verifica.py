"""Read the sealed v571 capsule and embedded history without extracting to disk."""
from collections import defaultdict
from hashlib import file_digest, sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile

SCOPE_SHA = "a1b04118f9469deb6ed07f97398da1757de3df246f98aa2e8b600ae5601015fe"
CAPSULE_SHA = "16276ed6372b09cec3f600cb0a0f77359b95c47c6367b42d98e0dd09d4d345fd"
BLOCK = 1024 * 1024
CONTAINER_LIMIT = 4 * BLOCK


def require(condition, label):
    if not condition:
        raise ValueError(label)


class Ranges:
    def __init__(self, rows, length, contiguous=False):
        self.rows = rows
        self.index = 0
        self.digest = sha256()
        end = 0
        for row in rows:
            start, stop = row["start"], row["endExclusive"]
            require(end <= start < stop <= length, "RANGE_BOUNDS")
            require(not contiguous or end == start, "RANGE_GAP")
            end = stop
        require(not contiguous or end == length, "RANGE_END")

    def consume(self, data, offset):
        limit = offset + len(data)
        while self.index < len(self.rows):
            row = self.rows[self.index]
            start, stop = row["start"], row["endExclusive"]
            if start >= limit:
                break
            self.digest.update(data[max(0, start - offset):min(len(data), stop - offset)])
            if stop > limit:
                break
            require(self.digest.hexdigest() == row["sha256"], "RANGE_SHA:" + row["id"])
            self.digest = sha256()
            self.index += 1


def stream_knowledge(stream, size, expected, sections, reports):
    whole = sha256()
    lanes = (Ranges(sections, size, contiguous=True), Ranges(reports, size))
    position = 0
    peak = 0
    while part := stream.read(BLOCK):
        require(position + len(part) <= size, "KNOWLEDGE_SIZE")
        whole.update(part)
        view = memoryview(part)
        for lane in lanes:
            lane.consume(view, position)
        position += len(part)
        peak = max(peak, len(part))
    require(position == size and whole.hexdigest() == expected, "KNOWLEDGE_SHA")
    require(all(lane.index == len(lane.rows) for lane in lanes), "RANGE_INCOMPLETE")
    return peak


def positive_and_negative_controls():
    raw = b"abcXYZdef"
    row = lambda ident, a, b: dict(id=ident, start=a, endExclusive=b,
                                   sha256=sha256(raw[a:b]).hexdigest())
    sections = [row("prefix", 0, 3), row("body", 3, 9)]
    reports = [row("embedded", 3, 6)]
    digest = sha256(raw).hexdigest()

    class ShortReads(BytesIO):
        def read(self, size):
            return super().read(min(size, 2))

    def verify(data, ranges, embedded):
        return stream_knowledge(ShortReads(data), len(raw), digest, ranges, embedded)

    require(verify(raw, sections, reports) == 2, "SPLIT_RANGE_FIXTURE")
    checks = [
        ("alteredBytes", "RANGE_SHA:", (b"abcXqZdef", sections, reports)),
        ("truncated", "KNOWLEDGE_SHA", (raw[:-1], sections, reports)),
        ("gap", "RANGE_GAP", (raw, [sections[0], row("gap", 4, 9)], reports)),
        ("overlap", "RANGE_BOUNDS", (raw, sections, [*reports, row("overlap", 5, 6)])),
        ("wrongReportDigest", "RANGE_SHA:embedded",
         (raw, sections, [dict(reports[0], sha256="0" * 64)])),
    ]
    for name, prefix, args in checks:
        try:
            verify(*args)
        except ValueError as error:
            require(str(error).startswith(prefix), name)
        else:
            raise ValueError(name)
    return ["splitAcrossReads", *(name for name, _, _ in checks)]


def verify_capsule(path, scope):
    top = scope["topLevel"]
    nested = scope["nestedArchiveMembers"]
    sections = scope["serializedKnowledgeRanges"]
    reports = scope["embeddedReports"]
    require((len(top), len(nested), len(sections), len(reports)) == (32, 69, 142, 708),
            "MANIFEST_COVERAGE")
    knowledge = [row for row in top if row["sha256"] == scope["knowledgeSha256"]]
    require(len(knowledge) == 1, "KNOWLEDGE_ID")
    knowledge_id = knowledge[0]["id"]
    boundaries = {row["id"]: row for row in sections}
    require(len(boundaries) == len(sections) and all(row["parent"] == knowledge_id for row in sections),
            "RANGE_PARENTS")
    require(len({row["id"] for row in reports}) == len(reports), "REPORT_IDS")
    for row in reports:
        owner = boundaries[row["parent"]]
        require(owner["start"] <= row["start"] < row["endExclusive"] <= owner["endExclusive"],
                "REPORT_PARENT")

    children = defaultdict(list)
    for row in nested:
        children[row["parent"]].append(row)
    visited = set()
    buffer = 0

    def traverse(archive, expected, depth=0):
        nonlocal buffer
        require(depth <= 8, "ARCHIVE_DEPTH")
        found = [entry for entry in archive.infolist() if not entry.is_dir()]
        listed = {row["member"]: row for row in expected}
        require(len(found) == len(listed) == len(expected) and
                {entry.filename for entry in found} == set(listed), "ARCHIVE_INVENTORY")
        for entry in found:
            row = listed[entry.filename]
            ident = row["id"]
            require(entry.file_size == row["bytes"] and ident not in visited, "ARCHIVE_MEMBER")
            visited.add(ident)
            with archive.open(entry) as stream:
                if ident == knowledge_id:
                    require(entry.file_size == scope["knowledgeBytes"], "KNOWLEDGE_LENGTH")
                    buffer = stream_knowledge(stream, entry.file_size, row["sha256"], sections, reports)
                elif entry.filename.lower().endswith((".npz", ".zip")):
                    require(entry.file_size <= CONTAINER_LIMIT, "NESTED_CONTAINER_LIMIT")
                    payload = stream.read(CONTAINER_LIMIT + 1)
                    require(sha256(payload).hexdigest() == row["sha256"], "NESTED_CONTAINER_SHA")
                    with ZipFile(BytesIO(payload)) as child:
                        traverse(child, children[ident], depth + 1)
                else:
                    require(file_digest(stream, "sha256").hexdigest() == row["sha256"], "MEMBER_SHA")

    with path.open("rb") as source:
        require(file_digest(source, "sha256").hexdigest() == CAPSULE_SHA and
                source.tell() == scope["capsuleBytes"], "CAPSULE_SHA")
        source.seek(0)
        with ZipFile(source) as archive:
            traverse(archive, top)
    require(visited == {row["id"] for row in [*top, *nested]} and buffer > 0, "VISITED_COVERAGE")
    return dict(capsuleSha256=CAPSULE_SHA, capsuleBytes=scope["capsuleBytes"],
                knowledgeSha256=scope["knowledgeSha256"], knowledgeBytes=scope["knowledgeBytes"],
                directMembers=len(top), nestedMembers=len(nested),
                knowledgeSections=len(sections) - 1, preludeVerified=True,
                embeddedReports=len(reports), largestKnowledgeReadBytes=buffer)


def main():
    manifest, disk_h, disk_k = map(Path, sys.argv[1:])
    pinned = manifest.read_bytes()
    require(sha256(pinned).hexdigest() == SCOPE_SHA, "SCOPE_SHA")
    scope = json.loads(pinned)
    require(scope["capsuleSha256"] == CAPSULE_SHA, "SCOPE_CAPSULE_BINDING")
    controls = positive_and_negative_controls()
    h = verify_capsule(disk_h, scope)
    k = verify_capsule(disk_k, scope)
    require(h == k, "STORAGE_READBACK_DIVERGENCE")
    print(json.dumps(dict(schema="BKL046_V571_TWO_VOLUME_STREAMED_READBACK_V1", scopeSha256=SCOPE_SHA,
                          volumes={"H": h, "K": k}, testControls=controls,
                          uncompressedTemporaryFileBytes=0, publicationOccurred=False,
                          publisherInvoked=False, distributionAuthorized=False,
                          completeGithubTransferVerified=False, scientificClosures=0),
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
