"""Integration test using derived bytes only, never an acquisition provenance claim."""
from pathlib import Path
import runpy
import tempfile

trial = runpy.run_path(str(Path(__file__).with_name("rehearse-bkl050-july-recovery.py")))
git, require = trial["git"], trial["require"]
revision = git("rev-parse", "HEAD").decode().strip()
index_before = git("ls-files", "--stage", "-z", "--", "data/sessions")
names = git("ls-tree", "-r", "--name-only", "-z", revision, "--", "data/sessions/2026/07")
keys = [Path(name.decode()) for name in names.split(b"\0") if b"/raw/" in name]
require(len(keys) == 21, "Unexpected test inventory")
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    for key in keys:
        dest = (root / key).resolve()
        require(dest.is_relative_to(root), "Unexpected destination")
        dest.parent.mkdir(parents=True, exist_ok=True)
        data = git("show", revision + ":" + key.as_posix())
        dest.write_bytes(data.replace(b"\n", b"\r\n"))
    result = trial["rehearse"](root)
    require(result["trial_exact"] and not result["source_exact"], "Wrong source/trial outcome")
    require(result["rollback_tree_identical"], "Trial rollback failed")
    (root / keys[0]).write_bytes(b"invalid")
    try:
        trial["rehearse"](root)
    except ValueError as exc:
        require(str(exc) == "Candidate set incomplete", "Unexpected failure mode")
    else:
        raise ValueError("Invalid candidate accepted")
require(index_before == git("ls-files", "--stage", "-z", "--", "data/sessions"), "Source index changed")
print("PASS disposable July rehearsal, rollback and invalid candidate rejection. HEAD still differs.")
