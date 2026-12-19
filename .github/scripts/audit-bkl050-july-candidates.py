"""Read-only July candidate check. Never substitutes for the strict HEAD audit."""
import argparse
import json
from pathlib import Path
import runpy
import subprocess

audit = runpy.run_path(str(Path(__file__).with_name("audit-bkl050-raw-integrity.py")))
classify = audit["classify"]
JULY = Path("data/sessions/2026/07")


def git(*args):
    return subprocess.check_output(["git", *args])


def candidate_bytes(root, key, stored, entry):
    # Fail closed on links, missing paths, unexpected sizes and non-regular files.
    path = root
    for part in key.parts:
        if part in ("", ".", "..") or ":" in part or "/" in part or "\\" in part:
            raise ValueError("Unexpected path")
        path = path / part
        if path.is_symlink() or path.is_junction():
            raise ValueError("Linked candidate")
    if not path.is_file() or path.stat().st_size != entry["size_bytes"]:
        return None
    candidate = path.read_bytes()
    if classify(candidate, entry["size_bytes"], entry["sha256"]) != "exact":
        return None
    return candidate if candidate.replace(b"\r\n", b"\n") == stored and b"\r" not in stored else None


def verify_candidate(root, key, stored, entry):
    return candidate_bytes(root, key, stored, entry) is not None


def check(root):
    revision = git("rev-parse", "HEAD").decode().strip()
    root = root.resolve(strict=True)
    counts = []
    for day in (14, 15, 16):
        sid = f"2026-07-{day}_2026-07-{day+1}"
        folder = JULY / sid
        manifest = git("show", revision + ":" + (folder / "manifest.json").as_posix())
        record = json.loads(manifest.decode("utf-8-sig"))
        if record["session_id"] != sid:
            raise ValueError("Wrong manifest")
        seen = set()
        matched = 0
        for entry in record["files"]:
            name = entry["path"].replace("\\", "/")
            if not name.startswith("raw/"):
                continue
            if any(part in ("", ".", "..") or ":" in part for part in name.split("/")):
                raise ValueError("Invalid manifest entry")
            key = folder / name
            if key in seen:
                raise ValueError("Duplicate reference")
            seen.add(key)
            stored = git("show", revision + ":" + key.as_posix())
            if classify(stored, entry["size_bytes"], entry["sha256"]) != "mismatch_crlf_reproducible":
                raise ValueError("Historical discrepancy changed, review before reuse")
            matched += verify_candidate(root, key, stored, entry)
        if len(seen) != 7:
            raise ValueError("July inventory changed")
        counts.append(matched)
    return dict(revision=revision, candidate_matches=counts, expected=21,
                provenance_verified=False, head_exact=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate_checkout", type=Path)
    result = check(parser.parse_args().candidate_checkout)
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if sum(result["candidate_matches"]) == result["expected"] else 1)
