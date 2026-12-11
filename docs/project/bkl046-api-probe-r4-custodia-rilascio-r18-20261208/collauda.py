"""Exercise the composed guardian release on a disposable directory on NTFS O:."""
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile

ROOT = Path("O:/BKL046-API-probe-R4-Custodia-Rilascio-R18-20261208")
CANDIDATE_SHA256 = "5067971e0a9852ad5568f31cd16cdd1d1c0fa248a67e03dcd628c0cb205fc124"
ORIGINAL = {"pid": 101, "callerPid": 102, "creationFiletime": 134412048000000000}


def require(condition, reason):
    if not condition:
        raise AssertionError(reason)


def reject(call, expected, message=None):
    try:
        call()
    except expected as error:
        require(message is None or message in str(error), f"Unexpected error: {error}")
        return error
    raise AssertionError("Unexpected success")


def load():
    candidate = ROOT / "coordinator-candidate.py"
    raw = candidate.read_bytes()
    require(sha256(raw).hexdigest() == CANDIDATE_SHA256, "Candidate hash")
    namespace = {"__name__": "candidate"}
    exec(compile(raw, str(candidate), "exec"), namespace)
    return namespace


def main():
    require(os.environ.get("COMPUTERNAME", "").casefold() == "dsg-shared", "Wrong host")
    module = load()
    lease_class = module["Lease"]
    write_new = module["write_new"]
    checks = []

    with tempfile.TemporaryDirectory(prefix="collaudo-", dir=ROOT) as folder:
        scratch = Path(folder)
        require(scratch.resolve().parent == ROOT.resolve(), "Scratch containment")

        def acquire(label, *, original=True, scanner=None):
            state = scratch / label
            lease = lease_class("BKL-051", label, state, scanner or (lambda: []), checked_release=True).acquire()
            active, acquired, original_name = lease.release_records.names
            if original:
                lease.write_record(original_name, ORIGINAL)
            return lease, state / active, state / acquired, state / original_name

        def no_release(lease, active, error_class, message):
            reject(lambda: lease.release_after_exit(0), error_class, message)
            require(active.is_file() and not lease.release_records.receipt.exists(), "Inactive or receipt present")
            lease.close_handle()
            reject(lambda: lease_class("BKL-051", "subsequent", lease.state,
                                      lambda: [], checked_release=True).acquire(),
                   RuntimeError, "UNRESOLVED_PREVIOUS_RESERVATION")

        lease, active, acquired, original = acquire("valid")
        originals = {path: path.read_bytes() for path in (acquired, original)}
        require(active.read_bytes() == originals[acquired], "Acquisition bytes")
        api = lease.release_records.api
        attempts = 0

        def guarded_receipt(path, value):
            nonlocal attempts
            for record in (active, acquired, original):
                for access in (0x40000000, 0x00010000):
                    error = reject(lambda: api.open(record, access, 7, 0), OSError)
                    require(error.winerror == 32, f"Unexpected share refusal: {error}")
                    attempts += 1
            write_new(path, value)

        module["write_new"] = guarded_receipt
        try:
            lease.release_after_exit(0)
        finally:
            lease.close_handle()
            module["write_new"] = write_new
        require(attempts == 6 and not active.exists(), "Release and handle exclusions")
        require(json.loads(lease.release_records.receipt.read_bytes())["parentExitCode"] == 0, "Released receipt")
        require(all(p.read_bytes() == data for p, data in originals.items()), "Originals changed")
        checks.append("ordinary release protects three records and preserves acquired and original")

        for slot in ("active", "acquired", "original"):
            lease, active, acquired, original = acquire("same-bytes-" + slot)
            path = {"active": active, "acquired": acquired, "original": original}[slot]
            raw = path.read_bytes()
            former = path.with_suffix(".before")
            path.rename(former)
            path.write_bytes(raw)
            require(path.read_bytes() == former.read_bytes() and
                    path.stat().st_ino != former.stat().st_ino, "Test replacement did not change identity")
            try:
                no_release(lease, active, RuntimeError, "RECORD_CHANGED")
            finally:
                lease.close_handle()
            checks.append("byte-identical replacement rejected: " + slot)

        lease, active, acquired, original = acquire("metadata-only")
        raw, facts = original.read_bytes(), original.stat()
        os.utime(original, ns=(facts.st_atime_ns, facts.st_mtime_ns + 100_000_000))
        require(original.read_bytes() == raw and original.stat().st_mtime_ns != facts.st_mtime_ns, "Timestamp not changed")
        try:
            no_release(lease, active, RuntimeError, "RECORD_CHANGED")
        finally:
            lease.close_handle()
        checks.append("metadata-only change rejected")

        lease, active, acquired, original = acquire("unexpected-file-shape")
        alias = original.with_suffix(".link")
        os.link(original, alias)
        try:
            no_release(lease, active, RuntimeError, "RECORD_TYPE_OR_SIZE")
        finally:
            lease.close_handle()
        checks.append("additional hard link rejected")

        lease, active, acquired, original = acquire("bind-incomplete", original=False)
        try:
            no_release(lease, active, RuntimeError, "INCOMPLETE_BINDING")
        finally:
            lease.close_handle()
        checks.append("partial binding rejected")

        lease, active, acquired, original = acquire("nonzero")
        try:
            reject(lambda: lease.release_after_exit(37), RuntimeError, "PARENT_FAILED_RESERVATION_RETAINED")
            require(active.exists() and not lease.release_records.receipt.exists(), "Nonzero released")
        finally:
            lease.close_handle()
        checks.append("nonzero original exit retains reservation")

        scans = iter([[], [777]])
        lease, active, acquired, original = acquire("native-still-visible", scanner=lambda: next(scans))
        try:
            no_release(lease, active, RuntimeError, "PIXINSIGHT_STILL_PRESENT_RESERVATION_RETAINED")
        finally:
            lease.close_handle()
        checks.append("positive process scanner retains reservation")

        lease, active, acquired, original = acquire("preexisting-release")
        lease.release_records.receipt.write_bytes(b"fixture receipt collision")
        try:
            reject(lambda: lease.release_after_exit(0), FileExistsError)
            require(active.exists() and lease.release_records.receipt.read_bytes() == b"fixture receipt collision",
                    "Receipt collision overwritten")
            reject(lambda: lease.release_after_exit(0), RuntimeError, "ALREADY_ATTEMPTED")
        finally:
            lease.close_handle()
        checks.append("receipt collision preserves original and consumes attempt")

        lease, active, acquired, original = acquire("delete-failed")
        saved = active.read_bytes()
        def deny_delete(_):
            raise ctypes.WinError(5)
        lease.release_records.api.delete_on_close = deny_delete
        try:
            error = reject(lambda: lease.release_after_exit(0), OSError)
            require(error.winerror == 5 and active.read_bytes() == saved and
                    lease.release_records.receipt.is_file(), "Partial outcome must remain held")
            reject(lambda: lease.release_after_exit(0), RuntimeError, "ALREADY_ATTEMPTED")
        finally:
            lease.close_handle()
        reject(lambda: lease_class("BKL-051", "retry", lease.state, lambda: [], checked_release=True).acquire(),
               RuntimeError, "UNRESOLVED_PREVIOUS_RESERVATION")
        checks.append("post-receipt delete failure retains active and prevents another acquisition")

    require(not scratch.exists(), "Scratch cleanup")
    print(json.dumps({"schema":"BKL046_API_PROBE_R4_RELEASE_CUSTODY_R18_NTFS_V1", "checks":checks,
                      "candidateSha256":CANDIDATE_SHA256, "writeOrDeleteConflicts":attempts,
                      "canonicalRegistryAccesses":0, "nativeAdmissionRequested":False, "pixInsightStarted":False},
                      sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
