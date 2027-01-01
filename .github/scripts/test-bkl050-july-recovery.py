"""Integration test using derived bytes only, never an acquisition provenance claim."""
from pathlib import Path
import json
import subprocess
import runpy
import tempfile

trial = runpy.run_path(str(Path(__file__).with_name("rehearse-bkl050-july-recovery.py")))
git, require = trial["git"], trial["require"]
revision = git("rev-parse", "HEAD").decode().strip()
index_before = git("ls-files", "--stage", "-z", "--", "data/sessions")
names = git("ls-tree", "-r", "--name-only", "-z", revision, "--", "data/sessions/2026/07")
keys = [Path(name.decode()) for name in names.split(b"\0") if b"/raw/" in name]
require(len(keys) == 21, "Unexpected test inventory")
sessions = sorted({key.parts[4] for key in keys})
require(sessions == [f"2026-07-{d}_2026-07-{d+1}" for d in (14, 15, 16)], "Unexpected July sessions")
weather = runpy.run_path(str(trial["HERE"] / "generate-allsky-night-weather.py"))


def projection(directory, counts):
    code = """
        import {projectCatalogPackages} from './.github/scripts/session-package-transfer.mjs';
        import {readFileSync} from 'node:fs';
        const ids=JSON.parse(process.argv[2]);
        const catalog=JSON.parse(readFileSync('docs/data/scientific-session-catalog.json','utf8'));
        const sessions=catalog.sessions.filter(s=>ids.includes(s.sessionId));
        process.stdout.write(JSON.stringify(await projectCatalogPackages(process.argv[1],{sessions})));
    """
    raw = subprocess.check_output(["node", "--input-type=module", "-e", code, str(directory),
                                   json.dumps(sessions)], cwd=trial["HERE"].parents[1])
    records = json.loads(raw)["records"]
    require([r["sessionId"] for r in records] == sessions, "Missing July package")
    for record in records:
        expected = counts[record["sessionId"]]
        state = "VERIFIED" if expected == 7 else "INCOMPLETE"
        require(record["fileCount"] == 7 and record["verifiedFileCount"] == expected
                and record["state"] == state, "Incorrect transfer evidence")
    return raw


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    for sid in sessions:
        manifest = trial["candidates"]["JULY"] / sid / "manifest.json"
        (root / manifest).parent.mkdir(parents=True)
        (root / manifest).write_bytes(git("show", revision + ":" + manifest.as_posix()))
    for key in keys:
        dest = (root / key).resolve()
        require(dest.is_relative_to(root), "Unexpected destination")
        dest.parent.mkdir(parents=True, exist_ok=True)
        data = git("show", revision + ":" + key.as_posix())
        dest.write_bytes(data)
    original = projection(root, dict.fromkeys(sessions, 0))
    before = weather["collect_nights"](root)
    require(before[1] == {"20260714", "20260715", "20260716"} and not before[2], "Missing July CSV")
    for key in keys:
        dest = root / key
        data = dest.read_bytes()
        dest.write_bytes(data.replace(b"\n", b"\r\n"))
    complete = dict.fromkeys(sessions, 7)
    projection(root, complete)
    require(weather["collect_nights"](root) == before, "Weather changed in trial")
    result = trial["rehearse"](root)
    require(result["trial_exact"] and not result["source_exact"], "Wrong source/trial outcome")
    require(result["rollback_tree_identical"], "Trial rollback failed")
    damaged = root / keys[0]
    with damaged.open("r+b") as stream:
        first = stream.read(1)
        stream.seek(0)
        stream.write(bytes([first[0] ^ 1]))
    projection(root, {**complete, keys[0].parts[4]: 6})
    try:
        trial["rehearse"](root)
    except ValueError as exc:
        require(str(exc) == "Candidate set incomplete", "Unexpected failure mode")
    else:
        raise ValueError("Invalid candidate accepted")
    for key in keys:
        (root / key).write_bytes(git("show", revision + ":" + key.as_posix()))
    require(projection(root, dict.fromkeys(sessions, 0)) == original, "Transfer rollback failed")
    require(weather["collect_nights"](root) == before, "Weather rollback failed")
print("PASS July transfer 0/21, 21/21, 20/21 and rollback, weather unchanged")
require(index_before == git("ls-files", "--stage", "-z", "--", "data/sessions"), "Source index changed")
print("PASS disposable July rehearsal, rollback and invalid candidate rejection. HEAD still differs.")
