from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

here = Path(__file__).parent
verifier = here / "verifica.py"
base_code = verifier.read_text(encoding="utf-8").split("\nwith subprocess.Popen", 1)[0]
scope = {"__file__": str(verifier)}
exec(compile(base_code, str(verifier), "exec"), scope)
bare = sys.argv[1]
commit = "ff90e464db013bfe8ab02ea8ffb09f25b746b071"
prefix = "docs/project/bkl046-residual-evidence-v234/"


def blob(path):
    return subprocess.check_output(["git", "--git-dir", bare, "show", f"{commit}:{prefix}{path}"])


manifest = json.loads(blob("indice-kit.json"))
parts = []
for item in manifest["parts"]:
    data = blob(item["path"])
    if len(data) != item["bytes"] or sha256(data).hexdigest() != item["sha256"]:
        raise ValueError(f"Archive part differs: {item['path']}")
    parts.append(data)
kit = b"".join(parts)
if len(kit) != manifest["bytes"] or sha256(kit).hexdigest() != manifest["sha256"]:
    raise ValueError("Reconstructed archive differs")
with ZipFile(BytesIO(kit)) as archive:
    entries = [e for e in archive.infolist() if not e.is_dir()]
    if archive.testzip() is not None:
        raise ValueError("Reconstructed archive has a member with invalid CRC")
    if any(e.file_size > scope["limit"] for e in entries):
        raise ValueError("Reconstructed archive contains oversized entries")
    for entry in entries:
        scope["scan"](archive.read(entry), "reconstructed-IGAPS-kit", 1)
print(json.dumps({
    "schema": "BKL046_V1146_STRUCTURAL_JSON_SPLIT_ARCHIVE_V1", "sourceCommit": commit,
    "archiveSha256": manifest["sha256"], "verifiedParts": len(parts),
    "archiveBytes": len(kit), "regularMembers": len(entries),
    "scanCounts": scope["counts"], "candidateMatches": scope["matches"],
    "boundedContainerLimitations": scope["limitations"]
}, indent=2, sort_keys=True))
