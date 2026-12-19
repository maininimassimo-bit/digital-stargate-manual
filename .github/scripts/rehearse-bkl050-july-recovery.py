"""Rehearse the July correction in a disposable bare Git directory, without commits."""
import argparse
import json
import os
from pathlib import Path
import runpy
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
candidates = runpy.run_path(str(HERE / "audit-bkl050-july-candidates.py"))
audit = candidates["audit"]
git = candidates["git"]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def inspect(tree_id, cwd, env, baseline):
    listing = subprocess.check_output(
        ["git", "ls-tree", "-r", "-z", tree_id, "--", "data/sessions", "docs/session-reports"],
        cwd=cwd, env=env,
    )
    tree = {}
    for item in listing.split(b"\0"):
        if not item:
            continue
        meta, name = item.split(b"\t", 1)
        mode, kind, oid = meta.split()
        require(kind == b"blob" and mode in (b"100644", b"100755"), "Unexpected entry")
        tree[name.decode()] = oid.decode()
    with subprocess.Popen(["git", "cat-file", "--batch"], cwd=cwd, env=env,
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
        result = audit["scan"](tree, lambda oid: audit["read_blob"](proc, oid), baseline)
        proc.stdin.close()
        require(proc.wait() == 0, "Incomplete object read")
    return result


def rehearse(root):
    root = root.resolve(strict=True)
    check = candidates["check"](root)
    require(check["candidate_matches"] == [7, 7, 7], "Candidate set incomplete")
    revision = check["revision"]
    objects = git("rev-parse", "--path-format=absolute", "--git-path", "objects").decode().strip()
    baseline = audit["load_baseline"]()
    # Do not inherit a caller's index, repository, object store or reference settings.
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    with tempfile.TemporaryDirectory() as tmp:
        def local(*args, data=None):
            return subprocess.check_output(["git", *args], input=data, cwd=tmp, env=env)

        local("init", "--quiet", "--bare", "--template=")
        require(Path(local("rev-parse", "--absolute-git-dir").decode().strip()).samefile(tmp),
                "Not an isolated repository")
        env["GIT_ALTERNATE_OBJECT_DIRECTORIES"] = objects
        local("read-tree", revision)
        before = inspect(revision, tmp, env, baseline)
        require(before["regression"]["passed"] and not before["exact_match"], "Review baseline")
        paths = set()
        for day in (14, 15, 16):
            folder = candidates["JULY"] / f"2026-07-{day}_2026-07-{day+1}"
            record = json.loads(local("show", revision + ":" + folder.as_posix() + "/manifest.json"))
            for entry in record["files"]:
                name = entry["path"].replace("\\", "/")
                if not name.startswith("raw/"):
                    continue
                key = folder / name
                rel = key.as_posix()
                stored = local("show", revision + ":" + rel)
                value = candidates["candidate_bytes"](root, key, stored, entry)
                require(value is not None, "Candidate changed")
                oid = local("hash-object", "-w", "--stdin", data=value).decode().strip()
                local("update-index", "--cacheinfo", "100644", oid, rel)
                paths.add(rel)
        trial = local("write-tree").decode().strip()
        changed = local("diff-tree", "--no-renames", "--no-commit-id", "-r", "--name-only",
                        "-z", revision, trial).decode().rstrip("\0").split("\0")
        require(len(paths) == 21 and set(changed) == paths, "Unexpected change set")
        after = inspect(trial, tmp, env, baseline)
        require(after["exact_match"] and after["tracked_raw"] == before["tracked_raw"],
                "Trial integrity failed")
        require(not after["regression"]["passed"] and
                after["regression"]["historical_missing_or_changed"] == len(paths),
                "Historical protection did not detect the trial")
        local("read-tree", revision)
        require(local("write-tree") == local("rev-parse", revision + "^{tree}"), "Rollback failed")
    require(git("rev-parse", "HEAD").decode().strip() == revision, "HEAD moved during rehearsal")
    return dict(revision=revision, changed_in_trial=len(paths), tracked_raw=after["tracked_raw"],
                trial_exact=after["exact_match"], trial_regression=after["regression"],
                rollback_tree_identical=True, source_exact=before["exact_match"],
                provenance_verified=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate_checkout", type=Path)
    print(json.dumps(rehearse(parser.parse_args().candidate_checkout), indent=2))
