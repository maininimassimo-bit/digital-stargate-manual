"""Verify the frozen service runtime and match its signed job to a live R4 lease."""

from hashlib import file_digest, sha256
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
from time import time_ns


ROOT = Path(__file__).resolve().parent
NODE = Path("C:/Program Files/DSG-MARS-v12-Signer/node.exe")
NODE_SHA = "b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484"
JOB_VERIFIER_SHA = "78c41de372462edb66c4df28498d42a3c1fe1e55ae1af4f0e7957c8ab3b33b0e"
MANIFEST_SHA = "e5b0d4a0a930acdf5722480a378fb788cd1aeed42e0e97250c12b06c0a15b477"
PARENT = "BKL046-MARS-DECam-Bootstrap-Padre-V4-R2-20261210"
MAX_INPUT = 98304
NATIVE_BUDGET_PIN = "998ce826a46bb0a04d09f0d49f7811d2403cc8f66333880b6730767d90c8474f"
WINDOWS_TO_UNIX_MS = 11_644_473_600_000
SHA = re.compile("[0-9a-f]{64}")


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def marker(info, limit):
    need(stat.S_ISREG(info.st_mode) and not getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
         and info.st_nlink == 1 and 0 < info.st_size <= limit, "DECAM_SCM_INPUT_FILE")
    return (info.st_dev, info.st_ino, info.st_birthtime_ns, info.st_mtime_ns, info.st_size)


def stable(path, limit):
    before = marker(path.lstat(), limit)
    with path.open("rb") as source:
        need(marker(os.fstat(source.fileno()), limit) == before, "DECAM_SCM_INPUT_DRIFT")
        raw = source.read(limit + 1)
        need(len(raw) == before[-1] and marker(os.fstat(source.fileno()), limit) == before,
             "DECAM_SCM_INPUT_DRIFT")
    need(marker(path.lstat(), limit) == before, "DECAM_SCM_INPUT_DRIFT")
    return raw, before


def digest(raw):
    return sha256(raw).hexdigest()


def unique(pairs):
    found = {}
    for key, value in pairs:
        need(key not in found, "DECAM_SCM_INPUT_DUPLICATE")
        found[key] = value
    return found


def load_manifest(installed_root):
    root = Path(installed_root)
    need(root.is_absolute() and root.resolve(strict=True) == root, "DECAM_SCM_RUNTIME_ROOT")
    raw, _ = stable(root / "manifest.json", 65536)
    need(digest(raw) == MANIFEST_SHA, "DECAM_SCM_RUNTIME_MANIFEST")
    manifest = json.loads(raw, object_pairs_hook=unique)
    files = manifest["files"]
    for row in files:
        relative = PurePosixPath(row["runtimePath"])
        need(not relative.is_absolute() and len(relative.parts) == 2 and
             all(part != ".." and "\\" not in part and ":" not in part for part in relative.parts),
             "DECAM_SCM_RUNTIME_PATH")
        path = root.joinpath(*relative.parts)
        need(path.resolve(strict=True) == path, "DECAM_SCM_RUNTIME_PATH")
        observed, _ = stable(path, row["size"])
        need(len(observed) == row["size"] and digest(observed) == row["sha256"],
             "DECAM_SCM_RUNTIME_FILE_PIN")
    return manifest


def same(left, right, fields):
    return all(key in left and key in right and type(left[key]) is type(right[key]) and left[key] == right[key]
               for key in fields)


def match_live(job, lease_before, lease_after, acquisition_sha256, handoff_sha256):
    need(same(job, lease_before, ("operation", "reservation", "activeSha256"))
         and same(lease_before, lease_after, tuple(lease_before))
         and job["acquisitionSha256"] == acquisition_sha256 and job["handoffSha256"] == handoff_sha256,
         "DECAM_SCM_JOB_R4_DRIFT")
    now = time_ns() // 1_000_000
    need(job["notBeforeMs"] <= now < job["expiresAtMs"], "DECAM_SCM_JOB_EXPIRED")


def session_deadline(job, lease, budget_raw, *, now_ms):
    need(digest(budget_raw) == NATIVE_BUDGET_PIN, "DECAM_SCM_JOB_NATIVE_BUDGET_PIN")
    budget = json.loads(budget_raw, object_pairs_hook=unique)
    need(budget["schema"] == "BKL046_DECAM_ORION_NATIVE_TIME_BUDGET_V1" and
         type(budget["parentOverallSeconds"]) is int and budget["parentOverallSeconds"] > 0,
         "DECAM_SCM_JOB_NATIVE_BUDGET")
    filetime = lease["originalParentFiletime"]
    need(type(filetime) is str and re.fullmatch("[1-9][0-9]{0,19}", filetime) and int(filetime) < 2**64,
         "DECAM_SCM_JOB_NATIVE_PARENT_TIME")
    origin = int(filetime) // 10_000 - WINDOWS_TO_UNIX_MS
    authority = job["authorityExpiresAtMs"]
    issued, dispatch_deadline = job["notBeforeMs"], job["expiresAtMs"]
    need(all(type(value) is int for value in (authority, issued, dispatch_deadline, now_ms)) and
         0 < origin <= issued <= now_ms < dispatch_deadline <= authority and
         0 < dispatch_deadline - issued <= 60_000, "DECAM_SCM_JOB_DISPATCH_WINDOW")
    deadline = min(authority, origin + budget["parentOverallSeconds"] * 1000)
    need(now_ms < deadline, "DECAM_SCM_JOB_NATIVE_SESSION_EXPIRED")
    return deadline


def verify(installed_root, request_file, expected_sha256, *, read_lease, acquisition_sha256, handoff_sha256, dispatcher_sha256):
    root, request = Path(installed_root), Path(request_file)
    need(request.is_absolute() and request.resolve(strict=True) == request and
         type(expected_sha256) is str and SHA.fullmatch(expected_sha256), "DECAM_SCM_INPUT_SCOPE")
    request_bytes, request_pin = stable(request, MAX_INPUT)
    need(digest(request_bytes) == expected_sha256, "DECAM_SCM_INPUT_PIN")
    envelope = json.loads(request_bytes, object_pairs_hook=unique)
    need(set(envelope) == {"chain", "job", "trustObservation"}, "DECAM_SCM_INPUT_FIELDS")
    runtime = load_manifest(root)
    verified = stable(ROOT / "verifica-richiesta.cjs", 65536)[0]
    need(digest(verified) == JOB_VERIFIER_SHA, "DECAM_SCM_JOB_VERIFIER_PIN")
    with NODE.open("rb") as stream:
        need(file_digest(stream, "sha256").hexdigest() == NODE_SHA, "DECAM_SCM_NODE_PIN")
    environment = {key: value for key, value in os.environ.items() if not key.upper().startswith("NODE_")}
    before = read_lease()
    answer = subprocess.run([NODE, ROOT / "verifica-richiesta.cjs"],
                            input=json.dumps({**envelope, "installedRoot": str(root),
                                              "installedDispatcherSha256": dispatcher_sha256}, ensure_ascii=True,
                                             separators=(",", ":"), allow_nan=False).encode("ascii"),
                            capture_output=True, timeout=8, env=environment, creationflags=subprocess.CREATE_NO_WINDOW)
    if answer.returncode != 0:
        message = answer.stderr.decode("ascii", "replace").strip()
        raise ValueError(message if re.fullmatch("(?:DECAM|MARS_AUTH)_[A-Z0-9_]{1,70}", message)
                         else "DECAM_SCM_JOB_REFUSED")
    job = json.loads(answer.stdout, object_pairs_hook=unique)
    need(stable(request, MAX_INPUT) == (request_bytes, request_pin), "DECAM_SCM_INPUT_DRIFT")
    parent_root = root / PARENT
    expected_archive = runtime["nativeParentArchive"]
    parent_manifest = stable(parent_root / "manifest-candidato.json", 65536)[0]
    parent_archive = stable(parent_root / "launcher-sorgenti.zip", expected_archive["size"])[0]
    need(digest(parent_manifest) == job["launcherManifestSha256"]
         and digest(parent_archive) == job["launcherArchiveSha256"] == expected_archive["sha256"]
         and len(parent_archive) == expected_archive["size"], "DECAM_SCM_PARENT_FILES")
    match_live(job, before, read_lease(), acquisition_sha256, handoff_sha256)
    budget = stable(ROOT / "budget-nativo.json", 4096)[0]
    deadline = session_deadline(job, before, budget, now_ms=time_ns() // 1_000_000)
    chain = {**envelope["chain"], "installedObserverManifestSha256": job["observerManifestSha256"]}
    return {"job": job, "entry": runtime["entry"], "sessionExpiresAtMs": deadline, "configuration": {
        "root": str(root), "chain": chain, "trustObservation": envelope["trustObservation"],
    }}
