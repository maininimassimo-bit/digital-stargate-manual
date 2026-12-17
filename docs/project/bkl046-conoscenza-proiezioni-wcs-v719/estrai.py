import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path


CAPSULE_SHA = "8f70099108fc3a0ca90341f681eb5d9d763096af7528d4ec6043779a34f1ec60"
ORDINALS = (194, 196, 197, 198, 201, 202, 205, 207, 208, 211, 212, 215, 216, 219, 220, 221, 222, 223, 224, 225, 226, 227, 228, 229, 230, 231, 232, 233, 234, 235, 236, 237, 238, 239, 242)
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