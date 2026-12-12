import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path


CAPSULE_SHA = "8f70099108fc3a0ca90341f681eb5d9d763096af7528d4ec6043779a34f1ec60"
ORDINALS = (46, 47, 48, 49, 50, 51, 52, 57, 59, 122, 178, 179, 249, 250, 251, 253, 254, 255, 256, 257, 258, 261, 262, 263, 264, 265, 266, 267, 268, 269, 270, 271, 272, 289, 290, 291)
SENSITIVE_MARKERS = re.compile(
    r"(?i)(?:[a-z]:[\\/]|\\\\[\w.]|https?://|[\w.+-]+@[\w-]+\.[\w.-]+|"
    r"password|passphrase|api.?key|private.?key|authorization:|bearer\s|"
    r"\b(?:g[h][porsu]_|github_pat_|sk-)[A-Za-z0-9_]{20,}\b)"
)


def extract(capsule, inventory, dest):
    rows = {row["ordinal"]: row for row in json.loads(inventory.read_bytes())["reports"]}
    with capsule.open("rb") as source:
        if hashlib.file_digest(source, "sha256").hexdigest() != CAPSULE_SHA:
            raise ValueError("Unexpected archive checksum")
        source.seek(0)
        with zipfile.ZipFile(source) as archive:
            members = archive.namelist()
            if len(set(members)) != len(members):
                raise ValueError("Repeated archive member")
            manifest = {
                row["ordinal"]: row for row in json.loads(archive.read("manifest.json"))["reports"]
            }
            for n in ORDINALS:
                row, metadata = rows[n], manifest[n]
                digest = metadata["sha256"]
                raw = archive.read(f"objects/{digest}.json")
                name = metadata["filename"]
                value = json.loads(raw)
                if (hashlib.sha256(raw).hexdigest() != digest or digest != row["sha256"]
                        or len(raw) != row["bytes"] or row["file"] != name
                        or row["reviewHints"] or not isinstance(value, dict)
                        or SENSITIVE_MARKERS.search(raw.decode("utf-8"))
                        or not re.fullmatch(r"[A-Za-z0-9.-]+\.json", name)):
                    raise ValueError(f"Original is not eligible: ordinal {n}")
                leaf = f"{n:04d}-{name}"
                with (dest / leaf).open("xb") as writer:
                    writer.write(raw)
                blob = hashlib.sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest()
                print(json.dumps(dict(ordinal=n, name=leaf, bytes=len(raw), sha256=digest, gitBlob=blob)))


if __name__ == "__main__":
    extract(*(Path(arg) for arg in sys.argv[1:]))