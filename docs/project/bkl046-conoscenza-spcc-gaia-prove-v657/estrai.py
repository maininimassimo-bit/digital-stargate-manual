import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path


CAPSULE_SHA = "8f70099108fc3a0ca90341f681eb5d9d763096af7528d4ec6043779a34f1ec60"
ORDINALS = (
    581, 586, 590, 591, 602, 603, 604, 605, 607, 610, 616, 617, 619, 620,
    621, 622, 624, 625, 640, 642, 646, 648, 650, 651, 652, 654, 663,
    664, 666, 667, 668, 669, 670, 683, 687, 689, 690, 691, 692, 693, 694,
    695, 696, 699, 700, 702, 703, 705, 706, 707,
)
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