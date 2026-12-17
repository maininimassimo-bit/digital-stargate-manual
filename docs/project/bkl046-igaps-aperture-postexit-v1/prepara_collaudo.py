"""Use the already sealed offline output as a post-exit fixture."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from aperture_postexit import snapshot, replay
from terminal_contract import SCOPE

source, lab, kit = map(Path, sys.argv[1:])
lab.mkdir()
raw = (source / "aperture-seal.json").read_bytes()
seal = json.loads(raw)
context = {key: seal[key] for key in SCOPE}
context.update(schema="BKL046_IGAPS_APERTURE_POSTEXIT_CONTEXT_V1",
               sealSha256=sha256(raw).hexdigest(),
               originalParent={key:seal[key] for key in ("pid","creationFiletime")},
               process=dict(pid=5530, creationFiletime="134400000010000002", sessionId=1, windowId="0x123"),
               pixInsightSha256="76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943",
               activeSha256="a"*64,originalSha256="b"*64, startedUtc="2026-11-30T00:00:00.000Z")
(lab / "context.json").write_text(json.dumps(context),encoding="ascii")
(lab / "seal.json").write_bytes(raw)
target = lab / "aperture-results.zip"
snapshot(source, target, context)
oracle, manifest = kit / "oracolo.json", kit / "manifest-calcolo.json"
with ZipFile(target) as original:
    files = {name:original.read(name) for name in original.namelist()}
for kind in ("changed-case","foreign-member"):
    bad = lab / (kind + ".zip")
    changed = dict(files)
    first = seal["cases"][0]["id"] + ".json"
    if kind == "changed-case":
        changed[first] += b" "
    else:
        changed["../elsewhere.json"] = changed.pop(first)
    with ZipFile(bad,"x") as archive:
        for name, data in changed.items():
            archive.writestr(name,data)
    content = bad.read_bytes()
    try:
        replay(content, sha256(content).hexdigest(), context, oracle, manifest)
    except ValueError as error:
        assert str(error) == {"changed-case":"IGAPS_APPOST_CASE_PIN",
                              "foreign-member":"IGAPS_APPOST_SET"}[kind]
    else:
        raise AssertionError(kind)
