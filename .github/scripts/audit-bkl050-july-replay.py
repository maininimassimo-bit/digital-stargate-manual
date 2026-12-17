"""Replay the three July 2026 sessions from Git blobs in disposable directories."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def git(*args):
    return subprocess.check_output(["git", *args])


def require(condition, message):
    if not condition:
        raise ValueError(message)


def main():
    if git(
        "status",
        "--porcelain",
        "--",
        "dsg-analytics",
        "data/sessions/2026/07",
        "docs/session-reports/2026/07",
    ).strip():
        raise ValueError("Use a clean checkout for the replay inputs")
    revision = git("rev-parse", "HEAD").decode().strip()
    code = [
        "dsg-analytics/analyzer/analyze_session.py",
        "dsg-analytics/reporter/generate_markdown_report.py",
        "dsg-analytics/session",
        "data/analytics/configurations/equipment-registry.csv",
    ]
    prefix = "data/sessions/2026/07"
    files = git(
        "ls-tree",
        "-r",
        "-z",
        revision,
        "--",
        prefix,
        "docs/session-reports/2026/07",
        *code,
    )
    blobs = {}
    for item in files.split(b"\0"):
        if not item:
            continue
        meta, name = item.split(b"\t", 1)
        mode, kind, oid = meta.split()
        require(kind == b"blob" and mode in (b"100644", b"100755"), "Unexpected entry")
        blobs[name.decode()] = oid.decode()
    sessions = sorted(
        str(Path(p).parent.as_posix()) for p in blobs if p.endswith("/manifest.json")
    )
    require(len(sessions) == 3, "Unexpected session inventory")
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        roots = [Path(tmp) / name for name in ("git", "crlf")]
        with subprocess.Popen(
            ["git", "cat-file", "--batch"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
        ) as proc:
            for name, oid in blobs.items():
                proc.stdin.write(oid.encode() + b"\n")
                proc.stdin.flush()
                got, kind, size = proc.stdout.readline().split()
                require(got.decode() == oid and kind == b"blob", "Unexpected blob")
                data = proc.stdout.read(int(size))
                require(
                    len(data) == int(size) and proc.stdout.read(1) == b"\n",
                    "Incomplete blob",
                )
                for root in roots:
                    path = root / name
                    require(
                        path.resolve().is_relative_to(root.resolve()), "Invalid path"
                    )
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(data)
            proc.stdin.close()
            require(proc.wait() == 0, "Git failed")
        for session in sessions:
            manifest = json.loads((roots[0] / session / "manifest.json").read_bytes())
            require(manifest["session_id"] == Path(session).name, "Unexpected session")
            tracked = {p for p in blobs if p.startswith(session + "/raw/")}
            require(len(tracked) == 7, "Unexpected RAW count")
            for entry in manifest["files"]:
                relative = session + "/" + entry["path"].replace("\\", "/")
                if not relative.startswith(session + "/raw/"):
                    continue
                require(relative in tracked, "Unknown or duplicate file")
                tracked.remove(relative)
                path = roots[1] / relative
                raw = path.read_bytes()
                converted = raw.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
                require(
                    raw != converted
                    and len(converted) == entry["size_bytes"]
                    and hashlib.sha256(converted).hexdigest()
                    == entry["sha256"].lower(),
                    "Unexpected conversion",
                )
                path.write_bytes(converted)
            require(not tracked, "Missing manifest entry")
            metric = session + "/normalized/session-metrics.json"
            original = json.loads((roots[0] / metric).read_bytes())
            results = []
            reports = []
            for root in roots:
                (root / metric).unlink()
                for script, args in [
                    (code[0], ["--session", session]),
                    (
                        code[1],
                        ["--metrics", metric, "--output", session + "/report.md"],
                    ),
                ]:
                    subprocess.run(
                        [sys.executable, "-B", script, *args],
                        cwd=root,
                        check=True,
                        stdout=subprocess.DEVNULL,
                    )
                results.append(json.loads((root / metric).read_bytes()))
                reports.append((root / session / "report.md").read_bytes())
            for value in [original, *results]:
                del value["generated_at"]
            stored_report = (
                roots[0]
                / "docs/session-reports"
                / Path(session).relative_to("data/sessions")
                / "report-sessione.md"
            )
            same_report = stored_report.read_text(encoding="utf-8") == reports[
                0
            ].decode("utf-8").replace("\r\n", "\n")
            expected = session + "/raw/sqm/sqm-summary.json"
            absent = (
                expected not in blobs
                and original["sqm"]
                == dict(
                    state="NOT_AVAILABLE", quality="NOT_AVAILABLE", source_path=expected
                )
                and results[0]["sqm"]
                == dict(
                    state="NOT_AVAILABLE", quality="NOT_AVAILABLE", source_path=None
                )
            )
            copy = (
                dict(original, sqm=dict(original["sqm"], source_path=None))
                if absent
                else original
            )
            rows.append(
                dict(
                    stored_report=same_report,
                    only_absent_sqm_path=absent and copy == results[0],
                    session=Path(session).name,
                    files=7,
                    paired_metrics=results[0] == results[1],
                    paired_markdown=reports[0] == reports[1],
                    stored_metrics=results[0] == original,
                    differences=[
                        k
                        for k in sorted(original.keys() | results[0].keys())
                        if original.get(k) != results[0].get(k)
                    ],
                )
            )
    print(json.dumps(dict(revision=revision, rows=rows), indent=2))
    if not all(
        row["paired_metrics"]
        and row["paired_markdown"]
        and row["stored_report"]
        and (row["stored_metrics"] or row["only_absent_sqm_path"])
        for row in rows
    ):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
