"""Build the uninstalled 59-member MARS/K R4 fixture from reviewed R3 bytes."""
from hashlib import sha256
import json
from pathlib import Path
import sys


root=Path(__file__).parent.resolve()
source=Path(sys.argv[1]).resolve(strict=True)
stage=root/"replica-v2"
assert not stage.exists() and stage.drive=="C:"


def sha(raw):
    return sha256(raw).hexdigest()


def read(path,expected):
    raw=path.read_bytes()
    assert sha(raw)==expected,path.name
    return raw


def write(leaf,raw):
    output=stage/leaf
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open("xb") as stream:
        stream.write(raw)


manifest=json.loads(read(source/"manifest-scm.json",
    "4b6b3eeafd3c3e2cac1c53b06a55f2e1b7148cc3550e5c120eb45813640a8e62"))
assert len(manifest["files"])==58
replacements={"controller_dispatch.py","ingresso_interattivo.py","launcher_orientamento.py"}
for row in manifest["files"]:
    leaf=Path(row["file"])
    assert len(leaf.parts)==2 and leaf.parts[0]=="probe" and ".." not in leaf.parts
    raw=read(source/leaf,row["sha256"])
    assert len(raw)==row["bytes"]
    if leaf.name in replacements:
        raw=(root/"overlay"/leaf.name).read_bytes()
        row.update(sha256=sha(raw),bytes=len(raw))
        replacements.remove(leaf.name)
    write(leaf,raw)
assert not replacements
new=(root/"overlay/r4_binding.py").read_bytes()
write(Path("probe/r4_binding.py"),new)
manifest["files"].append(dict(file="probe/r4_binding.py",bytes=len(new),sha256=sha(new)))
manifest["files"].sort(key=lambda row:row["file"])
raw=json.dumps(manifest,sort_keys=True,separators=(",",":")).encode()
write(Path("manifest-scm.json"),raw)
loader=read(source/"carica_scm.py","cca0e926f0c083d189cee3b3ab55bcb7ebc2576293d638515a02f839cb8245b8")
write(Path("carica_scm.py"),loader)
print(sha(raw))
