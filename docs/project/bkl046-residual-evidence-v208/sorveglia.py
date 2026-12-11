"""Supervise the terminal exchange without losing the original Windows process handle."""
from hashlib import sha256
import json
import os
import time


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def finish(process, window, directory, binding, *, observe_console, authority,
           signed_review, read_stable, marker, terminal):
    """Close the original window only after a verified, owned console observation."""
    approved = signed_review()
    require(authority() == binding["generation"] and process.poll() is None,
            "terminal original authority unavailable")
    own = dict(window.identity)
    require(own["pid"] == binding["childPid"]
            and own["creationFiletime"] == binding["childCreationFiletime"],
            "terminal window does not belong to the bound child")
    console = observe_console(own.copy(), binding.copy())
    require(console["identity"] == own and console["reservation"] == binding["reservation"]
            and console["descriptorSha256"] == binding["descriptorSha256"]
            and console["generation"] == binding["generation"],
            "console observation belongs to another launch")
    require(console["idle"] is True and console["images"] == console["dialogs"] == 0
            and console["unsaved"] == 0, "unsafe or uncertain native window state")
    require(type(console["observedMs"]) is int and
            0 <= time.time_ns() // 1_000_000 - console["observedMs"] <= 20000,
            "native console observation stale")
    pin = marker(console["text"], directory, binding, authority, read_stable)
    require(console["receiptSha256"] == pin, "reviewed console receipt differs")
    raw = console["text"].encode("utf-8")
    with (directory / "owned-console.log").open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())

    def before_action():
        require(process.poll() is None and window.identity == own and signed_review() == approved,
                "review or original window changed before close")
        require(0 <= time.time_ns() // 1_000_000 - console["observedMs"] <= 20000,
                "native console observation stale")
        require(read_stable(directory / "owned-console.log", limit=65536)[0] == raw,
                "owned console changed")
        return authority()

    record = terminal(directory, binding, pin, read_stable, before_action, window)
    require(process.wait(timeout=20) == 0, "native process did not exit normally")
    result = dict(record, schema="BKL046_LAYOUT_ORIGINAL_NORMAL_EXIT_V1", reservation=binding["reservation"],
                  window=own, consoleSha256=sha256(raw).hexdigest(), childExitCode=0,
                  scientificClosures=0)
    with (directory / "normal-exit.json").open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(result, sort_keys=True)+"\n")
        stream.flush()
        os.fsync(stream.fileno())
    return result
