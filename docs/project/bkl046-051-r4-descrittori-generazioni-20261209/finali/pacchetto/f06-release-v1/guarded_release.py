"""Offline candidate for the guarded R4 BKL-051 release path."""
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import time

SCHEMA = "BKL051_RELEASE_WITH_CUSTODY_V1"
MAX_COMMAND = 20_480
CUSTODY_PIN = "ea39d91efc95f9cab34a2a6f60e94a66144069c1daf1e2bd8a0e33096e82fcfb"


def distinct_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("R4_RELEASE_DUPLICATE_KEY")
        result[key] = value
    return result


def decode(raw):
    if len(raw) > MAX_COMMAND or not raw.endswith(b"\n"):
        raise ValueError("R4_RELEASE_FRAME")
    value = json.loads(raw.decode("utf-8"), object_pairs_hook=distinct_keys)
    if type(value) is not dict or set(value) != {
        "command", "reservation", "operation", "custody", "authority"
    } or value["command"] != SCHEMA:
        raise ValueError("R4_RELEASE_COMMAND")
    return value


def load_custody(source):
    raw = source.read_bytes()
    if sha256(raw).hexdigest() != CUSTODY_PIN:
        raise ValueError("R4_RELEASE_CUSTODY_SOURCE")
    namespace = {"__name__": "pinned_windows_custody"}
    exec(compile(raw, str(source), "exec"), namespace)
    return namespace


def release_bound(raw, lease, original, live_pid, *, execution, authorize, custody):
    command = decode(raw)
    record = lease.record
    if (record["milestone"] != "BKL-051" or
        command["reservation"] != record["reservation"] or
        command["operation"] != record["operation"]):
        raise ValueError("R4_RELEASE_WRONG_LEASE")
    manifest = command["custody"]
    if type(manifest) is not dict or type(manifest.get("execution")) is not str or Path(manifest["execution"]) != execution:
        raise ValueError("R4_RELEASE_WRONG_EXECUTION")
    with ExitStack() as stack:
        directories, streams = custody["open_scope"](manifest, stack)
        custody["reread"](directories, streams)
        # The installed guardian must supply a verifier rooted in trusted
        # configuration independent of the command. No permissive default.
        expires_at_ms = authorize(command, record, original.identity)
        if type(expires_at_ms) is not int:
            raise ValueError("R4_RELEASE_AUTHORITY")

        def before_commit():
            live_pid()
            if time.time_ns() // 1_000_000 >= expires_at_ms:
                raise TimeoutError("R4_RELEASE_AUTHORITY_EXPIRED")

        lease.release_after_exit(original.exit_code(), before_commit=before_commit)
    return {"status": "LEASE_RELEASED", "reservation": record["reservation"]}
