import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path


CAPSULE_SHA = "8f70099108fc3a0ca90341f681eb5d9d763096af7528d4ec6043779a34f1ec60"
ORDINALS = (182, 185, 190, 241, 440, 545, 563, 568, 593, 595, 611, 626, 628, 655, 661, 698)
PATHLIKE = re.compile(r"(?i)(?:\b[A-Z]:[\\/]|\\\\[^\\])")
OTHER_MARKERS = re.compile(
    r"(?i)https?://|[\w.+-]+@[\w-]+\.[\w.-]+|password|passphrase|api.?key|private.?key|"
    r"authorization:|bearer\s|\b(?:g[h][porsu]_|github_pat_|sk-)[A-Za-z0-9_]{20,}\b"
)
EMBEDDED = re.compile(
    r"(?im)license|copyright|(?:(?:^|\n)\s*(?:function|class|import|#include)\s+\w+)|data:image/|"
    r"BEGIN [A-Z ]+KEY|(?:^|[\s=:])[A-Za-z0-9+/]{120,}={0,2}(?:$|[\s,])"
)

def text_values(item):
    if isinstance(item, dict):
        for name, value in item.items():
            yield name
            yield from text_values(value)
    elif isinstance(item, list):
        for value in item:
            yield from text_values(value)
    elif isinstance(item, str):
        yield item


ARCHIVE = re.compile(
    r"F:[\\/]Codex[\\/]Produzione[\\/]2026-10-13[\\/]Digital-StarGate-PixInsight"
    r"[\\/](?:work|study|mirror|knowledge)(?:[\\/][A-Za-z0-9._ -]+)+", re.I
)


DATA_NAME = re.compile(r"\.(?:fits?|np[yz])\b", re.I)

def reviewed_strings(value):
    has_data_reference = False
    for text in text_values(value):
        if OTHER_MARKERS.search(text) or EMBEDDED.search(text):
            return False
        if PATHLIKE.search(text):
            if not ARCHIVE.fullmatch(text):
                return False
            if any(part in (".", "..") for part in re.split(r"[/\\]", text)):
                return False
        has_data_reference |= bool(DATA_NAME.search(text))
    return has_data_reference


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
                        or not set(row["reviewHints"]) <= {"absoluteDriveStrings", "embeddedFitsOrNumpyFilenames"} or not isinstance(value, dict)
                        or not reviewed_strings(value)
                        or not re.fullmatch(r"[A-Za-z0-9.-]+\.json", name)):
                    raise ValueError(f"Original is not eligible: ordinal {n}")
                leaf = f"{n:04d}-{name}"
                with (dest / leaf).open("xb") as writer:
                    writer.write(raw)
                blob = hashlib.sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest()
                print(json.dumps(dict(ordinal=n, name=leaf, bytes=len(raw), sha256=digest, gitBlob=blob)))


if __name__ == "__main__":
    extract(*(Path(arg) for arg in sys.argv[1:]))