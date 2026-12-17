"""Reconcile evidence from one layout run before returning a window and receipt."""
import argparse
from base64 import b64encode
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import sys
from types import ModuleType

OPERATION = "BKL046_DRIZZLE_LAYOUT_DSG_SHARED_001"


def digest(raw):
    return sha256(raw).hexdigest()


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def stable(path, limit):
    for component in (*reversed(path.parents), path):
        need(not component.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT, "evidence path redirected")
    entry = path.lstat()
    need(stat.S_ISREG(entry.st_mode) and entry.st_nlink == 1 and 0 < entry.st_size <= limit,
         "evidence extent or type differs")

    def fingerprint(info):
        return tuple(getattr(info, key) for key in
                     ("st_dev", "st_ino", "st_size", "st_mtime_ns", "st_birthtime_ns", "st_nlink"))

    expected = fingerprint(entry)
    with path.open("rb", buffering=0) as source:
        need(fingerprint(os.fstat(source.fileno())) == expected, "evidence changed at open")
        raw = source.read(limit + 1)
        need(len(raw) == entry.st_size and fingerprint(os.fstat(source.fileno())) == expected,
             "evidence changed while open")
    need(fingerprint(path.lstat()) == expected, "evidence changed after close")
    return raw, expected


def load_code(file, pin, globals_extra=None):
    need(file.resolve(strict=True) == file, "verifier path redirected")
    raw, _ = stable(file, 131072)
    need(digest(raw) == pin, "verifier bytes differ")
    namespace = {"__name__": file.stem, "__file__": str(file), **(globals_extra or {})}
    exec(compile(raw, str(file), "exec"), namespace)
    return namespace


def pinned_tools(candidate, subject_sha256):
    raw, _ = stable(candidate / "subject.json", 65536)
    need(digest(raw) == subject_sha256, "layout subject differs")
    subject = json.loads(raw)
    need(subject["schema"] == "BKL046_DRIZZLE_DEPLOYABLE_SUBJECT_V1" and subject["operation"] == OPERATION,
         "evidence subject protocol differs")
    source = subject["memberSha256"]
    def module(name):
        leaf = f"runtime/{name}.py"
        return load_code(candidate / leaf, source[leaf])
    return module, source["authority/layout-descriptor.json"]


def canonical_verifier(candidate, subject_sha256):
    module, _ = pinned_tools(candidate, subject_sha256)
    binding = ModuleType("binding")
    binding.__dict__.update(module("binding"))
    previous = sys.modules.get("binding")
    sys.modules["binding"] = binding
    try:
        collector = module("collect_binding")
    finally:
        if previous is None:
            del sys.modules["binding"]
        else:
            sys.modules["binding"] = previous
    installed_state = module("ammissione")["installed_state"]
    observe = module("preboot")["observe"]
    state = installed_state(stable)
    observer = collector["ProcessObservers"](collector["coordinator_module"]().toolhelp)
    native = module("native_identity")
    kernel = native["_api"]()
    read_records = collector["read_records"]

    def verify(expected):
        need(expected["operation"] == OPERATION and installed_state(stable) == state, "canonical authority scope differs")
        with observe(state, expected, observer, read_records, lambda handle: native["handle_facts"](kernel, handle)) as witness:
            current, _, _ = witness
            active, acquired, original = [row[0] for row in read_records(state, expected["guardianPid"])]
            generation = current()
            need(active == acquired and digest(active) == expected["activeSha256"] and
                 digest(original) == expected["originalSha256"] and generation == digest(active + original),
                 "canonical reservation bytes differ")
            return {"operation": OPERATION, "reservation": expected["reservation"], "generation": generation}

    return verify


def collect(directory, candidate, subject_sha256, session, executable, executable_sha256, verify_lease,
            *, process_reader=None):
    need(directory.is_absolute() and directory.resolve(strict=True) == directory, "layout directory redirected")
    need(re.fullmatch(r"BKL046-Drizzle-pipe-smoke-[A-Za-z0-9-]+", directory.name), "layout directory scope differs")
    module, descriptor_sha256 = pinned_tools(candidate, subject_sha256)
    terminal = module("terminale")
    console = module("terminale_console")
    parse = terminal["record"]
    original = {
        leaf: stable(directory / leaf, limit)
        for leaf, limit in (("layout-binding.json", 4096), ("helper-ready.json", 1024),
                            ("handoff.json", 8192), ("terminal.json", 4096))
    }
    original_bytes = {leaf: record[0] for leaf, record in original.items()}
    layout, helper, handoff = (parse(original_bytes[leaf]) for leaf in
                               ("layout-binding.json", "helper-ready.json", "handoff.json"))
    descriptor_raw, _ = stable(candidate / "authority/layout-descriptor.json", 16384)
    need(digest(descriptor_raw) == descriptor_sha256 == layout["descriptorSha256"],
         "independent descriptor differs")
    transport = handoff["binding"]
    nested = handoff["context"]["binding"]
    authority = handoff["context"]["authorityBinding"]
    live = verify_lease(authority)
    context = {
        "reservation": layout["reservation"], "descriptorSha256": layout["descriptorSha256"],
        "bindingSha256": digest(original_bytes["layout-binding.json"]), "generation": live["generation"],
        "childPid": transport["pid"], "childCreationFiletime": transport["creationFiletime"],
        "helperPid": helper["pid"], "helperCreationFiletime": nested["helperCreationFiletime"],
        "helperReadySha256": digest(original_bytes["helper-ready.json"]),
        "handoffSha256": digest(original_bytes["handoff.json"]),
    }
    need(live["reservation"] == context["reservation"] and live["operation"] == OPERATION and
         layout["operation"] == authority["operation"] == OPERATION and layout["subjectSha256"] == subject_sha256 and
         layout["parentPid"] == authority["pid"] and layout["parentCreationFiletime"] == authority["creationFiletime"],
         "independent reservation or parent differs")
    need(handoff["schema"] == "BKL046_DRIZZLE_LAYOUT_HELPER_HANDOFF_V1" and
         handoff["scope"] == "CANONICAL_LAYOUT_ONLY" and Path(handoff["output"]) == directory / "output" and
         all(nested[key] == value for key, value in transport.items()) and
         all(transport[key] == context[key] for key in ("reservation", "descriptorSha256", "bindingSha256")),
         "layout handoff differs")
    need(helper["schema"] == "BKL046_LAYOUT_HELPER_READY_V1" and helper["nonce"] == layout["launchNonce"] and
         helper["parentPid"] == nested["peerPid"] == authority["peerPid"] == context["childPid"] and
         nested["helperPid"] == authority["helperPid"] == context["helperPid"] and
         authority["peerCreationFiletime"] == context["childCreationFiletime"] and
         authority["helperCreationFiletime"] == context["helperCreationFiletime"] and
         nested["helperReadySha256"] == context["helperReadySha256"] and authority["reservation"] == context["reservation"],
         "helper ancestry or handoff differs")

    receipt_raw = original_bytes["terminal.json"]
    receipt_pin = digest(receipt_raw)
    proof = terminal["verify"](directory, context, receipt_pin, stable)
    native = console["native_evidence"](directory, context, stable, receipt_pin=receipt_pin)
    if process_reader is None:
        process_reader = module("ispeziona")["inspect"]
    observation = process_reader(candidate, subject_sha256, context["childPid"], context["childCreationFiletime"],
                                 session, executable, executable_sha256)
    need(verify_lease(authority) == live, "independent reservation changed")
    need(terminal["verify"](directory, context, receipt_pin, stable) == proof and
         console["native_evidence"](directory, context, stable, receipt_pin=receipt_pin) == native and
         all(stable(directory / leaf, len(row[0])) == row for leaf, row in original.items()),
         "evidence changed during the window observation")
    return {"identity": observation["identity"], "app": "process:" + observation["image"], "context": context,
            "receiptSha256": receipt_pin, "receiptBase64": b64encode(receipt_raw).decode("ascii")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("subject_sha256")
    parser.add_argument("directory", type=Path)
    parser.add_argument("session", type=int)
    parser.add_argument("executable", type=Path)
    parser.add_argument("executable_sha256")
    args = parser.parse_args()
    need(args.directory.parent == Path("O:/"), "run directory outside production volume")
    result = collect(args.directory, args.candidate, args.subject_sha256, args.session, args.executable,
                     args.executable_sha256, canonical_verifier(args.candidate, args.subject_sha256))
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
