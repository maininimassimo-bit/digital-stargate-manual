"""Freeze and replay the G191B2B review inputs in clean directories."""
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import zipfile


SUBJECT = "BKL046_G191B2B_REVIEW_SUBJECT_V1"
OPERATION = "BKL046_G191B2B_9661_DSG_SHARED_001"
FIXTURE = "632f61e66f42e5812815632c1b85ea4017c39296d74ab0db83069871c8275d9b"
COORDINATOR = "d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335"
REPORTS = {
    "fixture/collaudo.json": "a79c653dcfb3e346e71ec80097106cb5e32ad8cde473f472955f0c9b56ab7d42",
    "integration/collaudo.json": "80a54e8890c56d526475803d0dffa88a1f9eeaebb72ad73ae69c04615d67e18c",
    "postexit/collaudo.json": "20c687f4eec03f93cc1c9c4391d7a0decb3ac9fe4a9aa8edbe2e6a57c2f95a98",
    "renderer/collaudo.json": "9209081e701513c19cbe2ac02590ffcb5cdf001745ec58dad4ab9f426a71e83f",
    "evidence/riscontro.json": "db4ea0f2fee2f44a907a84c513707e5b3dd489348e934be47b7c8ff9b569f79b",
}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(raw):
    return sha256(raw).hexdigest()


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False)+"\n").encode()


def put(path, raw):
    with path.open("xb") as stream:
        stream.write(raw)


def safe_member(name):
    parts = PurePosixPath(name).parts
    require(len(parts) == 2 and all(re.fullmatch(r"[A-Za-z0-9_.-]+", part) and part not in (".","..")
                                  for part in parts), "Unexpected archive member path")


def build(root, staged_replica, output):
    scope = {
        "fixture": "fixture-pjsr", "integration": "integrazione-pjsr", "postexit": "postuscita",
        "renderer": "renderer-ticket", "evidence": "replica-R4",
    }
    files = {}
    for role, name in scope.items():
        source = root/f"BKL046-G191B2B-{name}-20261203"
        for item in source.iterdir():
            require(item.is_file() and not item.is_symlink(), "Unexpected bundle source type")
            files[f"{role}/{item.name}"] = item.read_bytes()
    for item in staged_replica.iterdir():
        require(item.is_file() and not item.is_symlink(), "Unexpected replica source type")
        files[f"replica/{item.name}"] = item.read_bytes()
    files["tools/revisione.py"] = Path(__file__).read_bytes()
    require(all(digest(files[name]) == expected for name,expected in REPORTS.items()), "Archived report differs")
    require(digest(files["fixture/fixture.zip"]) == FIXTURE, "Fixture differs")
    for name in files:
        safe_member(name)
    review = {
        "schema": SUBJECT,
        "milestone": "BKL-046", "operation": OPERATION, "requiredPixInsightBuild": 1719,
        "coordinatorSha256": COORDINATOR,
        "status": "READY_FOR_REVIEW",
        "arbApproved": False, "rqApproved": False, "nativeAdmission": False,
        "observedScope": "Emulated PJSR, isolated R4 registry, WinForms witness, ephemeral signer.",
        "productionPrerequisites": [
            "Approve exact review bytes and production launcher design",
            "Qualify custody of the scoped production signer",
            "Resolve the held canonical MARS reservation under the existing R4 procedure",
            "Require canonical R4 admission before starting PixInsight",
        ],
        "members": {name: {"bytes": len(raw), "sha256": digest(raw)} for name,raw in files.items()},
    }
    subject = encode(review)
    with zipfile.ZipFile(output, "x", compression=zipfile.ZIP_DEFLATED) as z:
        for name, raw in sorted({"review-subject.json":subject, **files}.items()):
            z.writestr(zipfile.ZipInfo(name), raw, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
    put(output.parent/"review-subject.json", subject)
    print(json.dumps({"archiveSha256": digest(output.read_bytes()), "subjectSha256": digest(subject),
                      "dataMembers": len(files)}, sort_keys=True))


def extract(package, expected_sha, dest):
    raw = package.read_bytes()
    require(digest(raw) == expected_sha, "Unverified review archive")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        subject_raw = archive.read("review-subject.json")
        subject = json.loads(subject_raw)
        members = subject["members"]
        require(subject["schema"] == SUBJECT and subject["operation"] == OPERATION
                and subject["coordinatorSha256"] == COORDINATOR and subject["status"] == "READY_FOR_REVIEW"
                and not (subject["arbApproved"] or subject["rqApproved"] or subject["nativeAdmission"]),
                "Unexpected review scope")
        require(sorted(archive.namelist()) == sorted(["review-subject.json", *members]), "Member set differs")
        dest.mkdir()
        for name, ref in members.items():
            safe_member(name)
            info = archive.getinfo(name)
            require(info.file_size == ref["bytes"] and info.file_size < 8 * 1024**2, "Unexpected member size")
            body = archive.read(info)
            require(digest(body) == ref["sha256"], f"Different member {name}")
            target = dest.joinpath(*PurePosixPath(name).parts)
            target.parent.mkdir(exist_ok=True)
            put(target, body)
        put(dest/"review-subject.json", subject_raw)
    return digest(subject_raw)


def invoke(command):
    result = subprocess.run([str(x) for x in command], capture_output=True, timeout=50)
    if result.returncode:
        detail = result.stderr[:8192].decode(errors="replace")
        raise RuntimeError(f"Replay exited with {result.returncode}: {detail}")
    return json.loads(result.stdout)


def replay(package, pin, scratch, node, coordinator=None):
    scratch.mkdir()
    extracted = scratch/"unpacked"
    subject_pin = extract(package,pin,extracted)
    fixed = extracted/"fixture"
    fixture_bytes = (fixed/"fixture.zip").read_bytes()
    require(digest(fixture_bytes) == FIXTURE, "Different numerical fixture")
    plain = scratch/"planes"
    plain.mkdir()
    with zipfile.ZipFile(io.BytesIO(fixture_bytes)) as archive:
        expected = {"manifest-scienza.json", *(f"g191b2b-{role}-{i}.f32"
                    for role in ("short","long","masks") for i in range(4))}
        require(sorted(archive.namelist())==sorted(expected), "Different fixture members")
        for name in expected:
            put(plain/name,archive.read(name))
    kit = scratch/"kit"
    (kit/"ingressi").mkdir(parents=True)
    for name in expected:
        folder = kit if name == "manifest-scienza.json" else kit/"ingressi"
        put(folder/name,(plain/name).read_bytes())

    working = {name: scratch/name for name in ("integration","postexit","renderer")}
    for folder in working.values():
        folder.mkdir()
    integration, postexit, renderer = (extracted/name for name in working)
    runs = {
        "fixture": [node,fixed/"collauda.cjs",fixed/"adattatore.js",fixed/"valuta.js",plain],
        "integration": [node,integration/"collauda.cjs",integration,working["integration"],kit],
        "postexit": [node,postexit/"collauda.cjs",postexit,working["postexit"],sys.executable,fixed/"collaudo.json"],
        "renderer": [node,renderer/"collauda.cjs",renderer,working["renderer"]],
    }
    for name, command in runs.items():
        old = json.loads((extracted/name/"collaudo.json").read_bytes())
        require(invoke(command) == old, f"Archived result differs for {name}")
    real_replica = False
    if coordinator:
        require(digest(coordinator.read_bytes()) == COORDINATOR, "Different R4 executable")
        base = extracted/"replica"
        out = scratch/"windows"
        out.mkdir()
        command = [sys.executable,"-I","-S","-B",base/"replay.py",base,out,fixed/"collaudo.json",
                   coordinator,node,base/"consumer.cjs"]
        expected = json.loads((extracted/"evidence/riscontro.json").read_bytes())
        require(invoke(command) == expected, "Archived Windows replica result differs")
        real_replica = True
    print(json.dumps({"archiveSha256":pin,"subjectSha256":subject_pin,"verifiedOfflineSuites":list(runs),
                      "windowsR4ReplicaReplayed":real_replica,"nativeAdmission":False,"pixInsightStarted":False},
                     sort_keys=True))


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="action",required=True)
    build_args = commands.add_parser("build")
    for name in ("root","staged_replica","output"):
        build_args.add_argument(name,type=Path)
    replay_args = commands.add_parser("replay")
    replay_args.add_argument("package",type=Path)
    replay_args.add_argument("pin")
    replay_args.add_argument("scratch",type=Path)
    replay_args.add_argument("node",type=Path)
    replay_args.add_argument("--coordinator",type=Path)
    values = vars(parser.parse_args())
    action = values.pop("action")
    (build if action == "build" else replay)(**values)


if __name__ == "__main__":
    main()
