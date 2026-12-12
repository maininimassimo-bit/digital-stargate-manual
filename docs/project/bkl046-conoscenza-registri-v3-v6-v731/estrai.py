import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path


CAPSULE_SHA = "8f70099108fc3a0ca90341f681eb5d9d763096af7528d4ec6043779a34f1ec60"
ORDINALS = (195, 206, 252, 260)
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



URLS = re.compile(r"""https?://[^\s<>"']+""", re.I)

LABEL_IDS = frozenset(
    prefix + name
    for name in ("Edit#__property_passwordMode__", "EphemerisFile#__property_copyright__",
                 "Security#__method_validPassword__")
    for prefix in ("", "pjsr_member:")
)
LEDGER_REF = "https://pixinsight.com/doc/tools/ImageIntegration/ImageIntegration.html"

def validate_ledger(value):
    requirements = value["requirements"]
    ids = {row["requirementId"] for row in requirements}
    if (len(ids) != 4920 or len(requirements) != len(ids)
            or set(value["documentaryStateReconciledRequirementIds"]) != ids
            or len(value["scientificFamilies"]) != 7
            or value["completeStudy"] is not False or value["activatedInPortal"] is not False):
        raise ValueError("Unexpected ledger identity scope")
    link_count = 0
    for text in text_values(value):
        if text in LABEL_IDS:
            continue
        if text == LEDGER_REF:
            link_count += 1
            continue
        if (PATHLIKE.search(text) or OTHER_MARKERS.search(text)
                or EMBEDDED.search(text) or URLS.search(text)):
            raise ValueError("Unreviewed text marker in ledger")
    if link_count != 1:
        raise ValueError("Unexpected public reference count")
    return ids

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
            prior_ids = None
            for n in ORDINALS:
                row, metadata = rows[n], manifest[n]
                digest = metadata["sha256"]
                raw = archive.read(f"objects/{digest}.json")
                name = metadata["filename"]
                value = json.loads(raw)
                ids = validate_ledger(value)
                if prior_ids is not None and prior_ids != ids:
                    raise ValueError("Requirement identities changed across versions")
                prior_ids = ids
                if (hashlib.sha256(raw).hexdigest() != digest or digest != row["sha256"]
                        or len(raw) != row["bytes"] or row["file"] != name
                        or row["reviewHints"] != ["referencesToExternalUrls"] or not isinstance(value, dict)
                        or not re.fullmatch(r"[A-Za-z0-9.-]+\.json", name)):
                    raise ValueError(f"Original is not eligible: ordinal {n}")
                leaf = f"{n:04d}-{name}"
                with (dest / leaf).open("xb") as writer:
                    writer.write(raw)
                blob = hashlib.sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest()
                print(json.dumps(dict(ordinal=n, name=leaf, bytes=len(raw), sha256=digest, gitBlob=blob)))


if __name__ == "__main__":
    extract(*(Path(arg) for arg in sys.argv[1:]))