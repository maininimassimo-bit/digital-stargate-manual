"""Bind a newly announced helper to the owned scientific process before configuring transport."""
from contextlib import contextmanager
from hashlib import sha256
import json
import re


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate announcement field")
        result[key] = value
    return result


def check_announcement(raw, nonce):
    require(re.fullmatch(r"[a-f0-9]{64}", nonce) is not None, "invalid launch nonce")
    require(0 < len(raw) <= 1024, "invalid announcement extent")
    row = json.loads(raw, object_pairs_hook=unique_keys)
    require(type(row) is dict and set(row) == {"schema", "nonce", "pid", "parentPid"},
            "invalid announcement fields")
    require(row["schema"] == "BKL046_LAYOUT_HELPER_READY_V1" and row["nonce"] == nonce,
            "announcement not for this launch")
    require(all(type(row[key]) is int and 0 < row[key] < 2**32 for key in ("pid", "parentPid")),
            "invalid announcement PID")
    return row


@contextmanager
def pin_helper(directory, nonce, science, observer, read_stable):
    """Keep the exact helper handle open while the caller publishes and verifies the handoff."""
    leaf = directory / "helper-ready.json"
    before = read_stable(leaf, limit=1024)
    row = check_announcement(before[0], nonce)
    parent, child = row["parentPid"], row["pid"]
    require(parent == science["pid"] and child != parent, "announcement parent mismatch")
    with observer.open(parent) as parent_handle, observer.open(child) as child_handle:
        handles = {parent: parent_handle, child: child_handle}
        actual = observer.sample(handles)
        require(actual[parent] == science, "original scientific process changed")
        require(actual[child]["parentPid"] == parent
                and actual[child]["creationFiletime"] >= science["creationFiletime"],
                "helper ancestry mismatch")

        def check_current():
            require(observer.sample(handles) == actual, "process facts changed")
            require(read_stable(leaf, limit=1024) == before, "announcement changed")

        check_current()
        yield {
            "helperPid": child,
            "helperCreationFiletime": str(actual[child]["creationFiletime"]),
            "helperReadySha256": sha256(before[0]).hexdigest(),
        }, check_current
        check_current()
