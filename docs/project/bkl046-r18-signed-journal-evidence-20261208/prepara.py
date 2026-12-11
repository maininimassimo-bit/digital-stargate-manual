"""Build unsigned NTFS evidence for the isolated signed-attestation test."""
from hashlib import sha256
import json
from pathlib import Path
import sys

reader, output = map(Path, sys.argv[1:])
raw = reader.read_bytes()
if sha256(raw).hexdigest() != "08e2a99bd02fa714674a2213be4d3c40a3c96926c6b942a572d399b7f5e9cd51":
    raise ValueError("Reader pin")
namespace = {"__name__": "pinned_recovery"}
exec(compile(raw, str(reader), "exec"), namespace)
api = namespace["file_api"]()
wire = namespace["wire"]
identifier = namespace["identifier"]

def file_id(path):
    with api.reader(path) as (handle, _):
        return identifier(api, handle)

def file_pin(path):
    return dict(id=file_id(path), sha256=sha256(path.read_bytes()).hexdigest())

journal = output / "journal"
authority = output / "authority"
for directory in (journal, authority):
    directory.mkdir()
directories = {}
for directory in (journal, authority):
    with api.directory(directory) as handle:
        directories[directory.name] = identifier(api, handle)
lock = output / "host.lock"
lock.touch(exist_ok=False)
process = dict(pid=7512, birth="134400708000000000", tid=8472, lock=file_id(lock))
reservation = "993d04bb-5ef2-4c45-8906-585ed31d1f6c"
pin = dict(process, reservation=reservation)
intent = journal / "consumed.json"
intent_bytes = wire(dict(schema="R18_STAGED_RESUME_CONSUMED_V1", pin=pin))
intent.write_bytes(intent_bytes)
intent_id = file_id(intent)
staged = authority / "staged.json"
staged.write_bytes(wire(dict(schema="R18_STAGED_RESUME_ANCHOR_V1", pin=pin,
                             journalId=directories["journal"], intentId=intent_id)))
receipt = journal / "resume-returned.json"
receipt.write_bytes(wire(dict(schema="R18_RESUME_RETURNED_V1", previousSuspendCount=1,
                              intentSha256=sha256(intent_bytes).hexdigest())))
print(json.dumps(dict(stage=dict(directories=directories, stage=file_pin(staged),
                                 intentId=intent_id, process=process),
                      seal=file_pin(receipt), reservation=reservation)))
