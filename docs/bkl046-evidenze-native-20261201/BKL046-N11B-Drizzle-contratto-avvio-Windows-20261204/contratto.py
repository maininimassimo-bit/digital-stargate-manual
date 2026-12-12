"""Render the pinned N11B Windows command. This module has no launch entry point."""
from hashlib import file_digest, sha256
from pathlib import Path
import stat


EXE = Path("C:/Program Files/PixInsight/bin/PixInsight.exe")
FLAGS = ("-n", "--automation-mode", "--no-focus-stealing", "--no-startup-scripts")
FORBIDDEN_PATH_CHARS = frozenset(',;"\r\n')
EARLY_OUTPUTS = ("ticket.json", "receipt.json", "frames.json", "state")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def ordinary(path, kind):
    info = path.lstat()
    require(not info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT, "N11B_LAUNCH_REPARSE")
    require(kind(info.st_mode), "N11B_LAUNCH_OBJECT_TYPE")


def command(stage, records, trusted_frame, stage_pin, libraries):
    """The caller supplies the authenticated R4 frame and holds the staged files."""
    adapter, _, context = libraries
    ref, q, _, _ = context
    root = Path(stage)
    require(root.is_absolute() and root.drive == "O:" and
            not (FORBIDDEN_PATH_CHARS & set(str(root))) and
            all(ord(c) >= 32 for c in str(root)) and
            all(part not in ("..", ".") and not part.endswith((" ", "."))
                and not any(c in part for c in '<>:|?*') for part in root.parts[1:]), "N11B_LAUNCH_PATH")
    for folder in (*reversed(root.parents), root):
        ordinary(folder, stat.S_ISDIR)
    require(root == root.resolve(strict=True), "N11B_LAUNCH_RESOLVED_PATH")
    for leaf in EARLY_OUTPUTS:
        require(not (root/leaf).exists() and not (root/leaf).is_symlink(), "N11B_LAUNCH_PREMATURE_OUTPUT")
    for leaf in ("entry.js", "stage-manifest.json", "plan.json"):
        ordinary(root/leaf, stat.S_ISREG)
    catalog = (root/"stage-manifest.json").read_bytes()
    expected, manifest, _, _ = adapter["admission"](records, trusted_frame, catalog, stage_pin, ref, q)
    entry = root/"entry.js"
    plan = root/"plan.json"
    require(digest(entry) == manifest["entrySha256"], "N11B_LAUNCH_ENTRY_PIN")
    body = plan.read_bytes()
    require(sha256(body).hexdigest() == manifest["planSha256"], "N11B_LAUNCH_PLAN_PIN")
    binding = q["decode"](body)
    require(binding["activation"] == {key:expected[key] for key in ("reservation","activeSha256","originalSha256")}
            and binding["operation"] == expected["operation"] and
            binding["output"] == (root/"receipt.json").as_posix(), "N11B_LAUNCH_PLAN_BINDING")
    for folder in reversed(EXE.parents):
        ordinary(folder, stat.S_ISDIR)
    ordinary(EXE, stat.S_ISREG)
    require(digest(EXE) == manifest["pixInsightSha256"], "N11B_LAUNCH_BINARY_PIN")
    return (str(EXE), *FLAGS, "--run="+str(entry))