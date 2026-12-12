"""Recover original historical BLU06 mailbox responses from a pinned archive."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

ARCHIVE = "ef668a6098d119d648fd2e86bc9905a737c5fbfa16ada0c201f0c2f8d09fddd5"
MEMBERS = "2dd727ae92a1c72486808359249fa20c1b7e37dca3737b865c8db680749cf5f4"
OPERATION = "970436b16065937e8d471588c21835c2"
BASE = "native-bundle/run/"
ANCHOR = "d6b2af2fe03eb875f54291015176a2b14b798d24a05183381a879550c19795ab"
NONCE = "47c2e4564701edbcfab328b192b06318"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def validate(sequence, candidate, retained, request, event, ack, previous):
    require(candidate == retained, "RESPONSE_COPY_NOT_IDENTICAL")
    response, req, evt, receipt = map(json.loads, (candidate, request, event, ack))
    require(all(x["operationRef"] == OPERATION and x["sequence"] == sequence
                for x in (response, req, evt, receipt)), "WRONG_OPERATION_OR_SEQUENCE")
    require(response["sessionNonce"] == req["sessionNonce"] == NONCE, "WRONG_SESSION")
    require(response["requestSha256"] == digest(request), "REQUEST_BYTES_DIFFER")
    require(response["retainedEventSha256"] == receipt["eventSha256"] == digest(event),
            "EVENT_BYTES_DIFFER")
    require(req["previousRequestSha256"] == previous[0] and evt["previousSha256"] == previous[1],
            "PREDECESSOR_DIFFERS")
    require(req["event"] == evt["event"], "PAYLOAD_DIFFERS")
    require(response["anchorSha256"] == receipt["anchorSha256"] == ANCHOR,
            "ANCHOR_DIFFERS")
    require(response["retentionVerified"] is True and receipt["retentionOnly"] is True,
            "RETENTION_NOT_VERIFIED")
    require(response["scientificAcceptance"] is False and receipt["scientificAcceptance"] is False,
            "UNEXPECTED_SCIENTIFIC_ACCEPTANCE")
    return evt["event"]["kind"]


def main(root, output):
    archive = root / "archives/bkl051-flat06-native-20261115-r1.zip"
    listed = root / "work/calibration-flat06-completed-evidence-gate-20261115-r1/ARCHIVE-MEMBERS.json"
    members = listed.read_bytes()
    require(digest(members) == MEMBERS, "MEMBER_MANIFEST_DIFFERS")
    expected = {item["member"]: item["source"] for item in json.loads(members)}
    require(len(expected) == 1187, "WRONG_MANIFEST_COUNT")
    expected["completed-gate/ARCHIVE-MEMBERS.json"] = {"byteLength": len(members), "sha256": MEMBERS}
    previous = (ANCHOR, ANCHOR)
    counts, recovered = Counter(), []
    with archive.open("rb") as source:
        h = sha256()
        for block in iter(lambda: source.read(1024 * 1024), b""):
            h.update(block)
        require(h.hexdigest() == ARCHIVE, "ARCHIVE_DIFFERS")
        source.seek(0)
        with ZipFile(source) as bundle:
            names = bundle.namelist()
            require(len(names) == len(set(names)) == len(expected) == 1188, "WRONG_MEMBER_COUNT")
            require(set(names) == set(expected), "WRONG_MEMBERSHIP")
            for name in names:
                raw = bundle.read(name)
                pin = expected[name]
                require(len(raw) == pin["byteLength"] and digest(raw) == pin["sha256"], name)
            for sequence in range(1, 16):
                index = f"{sequence:06d}"
                mail = BASE + f"native-work/{OPERATION}/mail/{index}"
                retained = BASE + f"native-retained/{OPERATION}"
                response = bundle.read(mail + ".response.json")
                saved = bundle.read(retained + f"/work/mail/{index}.response.json")
                request = bundle.read(mail + ".request.json")
                event = bundle.read(retained + f"/supervision/events/{index}.event.json")
                ack = bundle.read(retained + f"/supervision/events/{index}.ack.json")
                for suffix in (".request.ready", ".response.ready", ".response.committed"):
                    require(bundle.read(mail + suffix) ==
                            bundle.read(retained + f"/work/mail/{index}" + suffix), "MARKER_DIFFERS")
                kind = validate(sequence, response, saved, request, event, ack, previous)
                counts[kind] += 1
                recovered.append(dict(sequence=sequence, sha256=digest(response), length=len(response)))
                if sequence == 1:
                    verify_negative(sequence, response, saved, request, event, ack, previous)
                previous = (digest(request), digest(event))
    result = dict(schema="BKL051_F06_HISTORICAL_RESPONSE_READBACK_V1", archiveSha256=ARCHIVE,
                  memberManifestSha256=MEMBERS, membersVerified=len(expected), eventKinds=dict(counts),
                  recoveredResponses=recovered, negativeCases=4,
                  recoveredFromOriginalArchive=True, boundToFrozen336PhysicalRoster=False,
                  scientificAcceptance=False)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(result, indent=2) + "\n")


def verify_negative(seq, response, saved, request, event, ack, previous):
    for arguments, reason in (
        ((seq, response + b" ", saved, request, event, ack, previous), "RESPONSE_COPY_NOT_IDENTICAL"),
        ((seq, response, saved, request + b" ", event, ack, previous), "REQUEST_BYTES_DIFFER"),
        ((seq, response, saved, request, event + b" ", ack, previous), "EVENT_BYTES_DIFFER"),
        ((seq + 1, response, saved, request, event, ack, previous), "WRONG_OPERATION_OR_SEQUENCE"),
    ):
        try:
            validate(*arguments)
        except ValueError as exc:
            require(str(exc) == reason, "UNEXPECTED_REJECTION")
        else:
            raise ValueError("NEGATIVE_ACCEPTED")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
