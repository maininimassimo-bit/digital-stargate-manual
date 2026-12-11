from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analizza import NAMES, frozen, inputs


def main():
    root, volume, mirror = map(Path, sys.argv[1:])
    inputs(volume)
    members = {name: (root / name).read_bytes()
               for name in ("README.md", "analizza.py", "archivia.py", "protocollo.json", "riscontro.json", "replay.json")}
    if members["riscontro.json"] != members["replay.json"]:
        raise ValueError("Replay differs")
    if json.loads(members["riscontro.json"])["protocolSha256"] != sha256(members["protocollo.json"]).hexdigest():
        raise ValueError("Protocol differs")
    for folder, expected in NAMES.values():
        name = f"{folder}/riscontro.json"
        content = (volume / name).read_bytes()
        if sha256(content).hexdigest() != expected:
            raise ValueError(f"Changed input: {name}")
        members[name] = content
    mirror.mkdir()
    local, copy = (folder / f"{root.name}.zip" for folder in (root, mirror))
    with ZipFile(local, "x", ZIP_DEFLATED) as output:
        for name, content in members.items():
            output.writestr(name, content)
    raw = local.read_bytes()
    with copy.open("xb") as output:
        output.write(raw)
    for path in (local, copy):
        if path.read_bytes() != raw:
            raise ValueError(f"Archive copy differs: {path}")
        with ZipFile(path) as check:
            if check.namelist() != list(members) or any(check.read(k) != v for k, v in members.items()):
                raise ValueError(f"Archive members differ: {path}")
    frozen(root / "custodia.json", dict(archive=local.name, sha256=sha256(raw).hexdigest(),
           copies=2, members={k: sha256(v).hexdigest() for k,v in members.items()}))


if __name__ == "__main__":
    main()

