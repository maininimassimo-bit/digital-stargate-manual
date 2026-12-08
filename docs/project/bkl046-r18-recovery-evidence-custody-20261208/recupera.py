"""Classify an already-staged resume. This entry point only reads evidence."""
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path

import sys

FILES = Path("O:/BKL046-API-probe-R4-Custodia-Avvio-R18-20261208/release_custody.py")
FILES_PIN = "4445af66551a9986cc6cf50af049b63519e9f2fdea2a7054b032e77e553750cd"


def digest(raw):
    return sha256(raw).hexdigest()


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii") + b"\n"


def file_api():
    source = FILES.read_bytes()
    if digest(source) != FILES_PIN:
        raise ValueError("File reader pin")
    namespace = {"__name__": "pinned_release_custody"}
    exec(compile(source, str(FILES), "exec"), namespace)
    return namespace["WindowsFiles"]()


def identifier(api, handle):
    volume, value = api.identity(handle)
    return [str(volume), value.hex()]


def item(api, stack, leaf):
    try:
        handle, stream = stack.enter_context(api.reader(leaf))
        _, raw = api.snapshot(handle, stream)
        return ("read", identifier(api, handle), raw)
    except OSError as exc:
        if exc.winerror == 2:
            return ("missing", None, None)
        return ("unreadable", None, None)
    except RuntimeError:
        return ("unreadable", None, None)


def same_pin(value, pin):
    status, file_id, raw = value
    return status == "read" and file_id == pin["id"] and digest(raw) == pin["sha256"]


def result(state):
    return dict(state=state, holdReservation=True, resumeAllowed=False, releaseAllowed=False)


def classify(api, journal, authority, trusted):
    with ExitStack() as stack:
        try:
            chain = sorted(set((*journal.parents, journal, *authority.parents, authority)),
                           key=lambda path: len(path.parts))
            directories = {path: stack.enter_context(api.directory(path)) for path in chain}
        except (OSError, RuntimeError):
            return result("DIRECTORY_UNTRUSTED")
        for path, name in ((journal, "journal"), (authority, "authority")):
            if identifier(api, directories[path]) != trusted["directories"][name]:
                return result("DIRECTORY_UNTRUSTED")

        anchor = item(api, stack, authority / "staged.json")
        if not same_pin(anchor, trusted["stage"]):
            return result("STAGE_UNTRUSTED")
        pin = trusted["pin"]
        stage_doc = dict(schema="R18_STAGED_RESUME_ANCHOR_V1", pin=pin,
                         journalId=trusted["directories"]["journal"], intentId=trusted["intentId"])
        if anchor[2] != wire(stage_doc):
            return result("STAGE_UNTRUSTED")

        intent = item(api, stack, journal / "consumed.json")
        if intent[0] == "missing":
            return result("OUTCOME_UNKNOWN_INTENT_MISSING")
        expected = wire(dict(schema="R18_STAGED_RESUME_CONSUMED_V1", pin=pin))
        if intent != ("read", trusted["intentId"], expected):
            return result("OUTCOME_UNKNOWN_INTENT_UNTRUSTED")

        receipt = item(api, stack, journal / "resume-returned.json")
        seal = trusted["returnSeal"]
        if seal is None:
            return result("OUTCOME_UNKNOWN_RETURN_UNATTESTED")
        expected_receipt = wire(dict(schema="R18_RESUME_RETURNED_V1", intentSha256=digest(expected),
                                     previousSuspendCount=1))
        if not same_pin(receipt, seal) or receipt[2] != expected_receipt:
            return result("OUTCOME_UNKNOWN_RECEIPT_UNTRUSTED")
        return result("RETURN_RECORDED")


if __name__ == "__main__":
    journal_path, authority_path = (Path(arg).absolute() for arg in sys.argv[1:3])
    print(json.dumps(classify(file_api(), journal_path, authority_path, json.loads(sys.argv[3])),
                     sort_keys=True))
