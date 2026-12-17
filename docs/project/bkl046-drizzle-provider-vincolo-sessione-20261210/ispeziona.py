"""Read a live Windows process and its unique visible window without UI actions."""
import argparse
from contextlib import contextmanager
import ctypes
from ctypes import wintypes
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat

TOOLS = ("native_identity", "window_identity")
FILETIME = re.compile(r"[1-9][0-9]{14,19}")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def load_tools(candidate, subject_sha256):
    root = candidate.resolve(strict=True)
    subject = (root / "subject.json").read_bytes()
    require(sha256(subject).hexdigest() == subject_sha256, "original inspector subject differs")
    manifest = json.loads(subject)["memberSha256"]
    modules = []
    for name in TOOLS:
        leaf = f"runtime/{name}.py"
        file = root / leaf
        require(file.resolve(strict=True) == file, "original inspector module redirected")
        raw = file.read_bytes()
        require(sha256(raw).hexdigest() == manifest[leaf], "original inspector module changed")
        namespace = {"__name__": name, "__file__": str(file)}
        exec(compile(raw, str(file), "exec"), namespace)
        modules.append(namespace)
    return modules


def executable_facts(executable, expected_digest):
    require(executable.is_absolute() and executable.resolve(strict=True) == executable,
            "expected executable path is not canonical")
    attributes = executable.lstat()
    require(stat.S_ISREG(attributes.st_mode) and not attributes.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT,
            "expected executable is not an ordinary file")

    def fingerprint(row):
        return tuple(getattr(row, key) for key in
                     ("st_dev", "st_ino", "st_size", "st_mtime_ns", "st_birthtime_ns", "st_nlink"))

    require(0 < attributes.st_size <= 128 * 1024 * 1024, "expected executable extent")
    before = fingerprint(attributes)
    with executable.open("rb") as stream:
        require(fingerprint(os.fstat(stream.fileno())) == before, "expected executable changed at open")
        digest = sha256()
        size = 0
        while chunk := stream.read(1024 * 1024):
            size += len(chunk)
            require(size <= attributes.st_size, "expected executable grew during hashing")
            digest.update(chunk)
        require(size == attributes.st_size and fingerprint(os.fstat(stream.fileno())) == before,
                "expected executable changed during hashing")
    require(fingerprint(executable.lstat()) == before, "expected executable changed after hashing")
    require(digest.hexdigest() == expected_digest, "expected executable bytes differ")
    return before


@contextmanager
def observation_handle(api, pid):
    api.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    api.OpenProcess.restype = wintypes.HANDLE
    api.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
                                              ctypes.POINTER(wintypes.DWORD)]
    api.QueryFullProcessImageNameW.restype = wintypes.BOOL
    api.CloseHandle.argtypes = [wintypes.HANDLE]
    api.CloseHandle.restype = wintypes.BOOL
    handle = api.OpenProcess(0x00101000, False, pid)  # SYNCHRONIZE | PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        yield handle
    finally:
        api.CloseHandle(handle)


def process_image(api, handle):
    text = ctypes.create_unicode_buffer(32768)
    length = wintypes.DWORD(len(text))
    if not api.QueryFullProcessImageNameW(handle, 0, text, ctypes.byref(length)):
        raise ctypes.WinError(ctypes.get_last_error())
    return Path(text.value)


def inspect(candidate, subject_sha256, pid, creation_filetime, session, executable, expected_digest):
    require(0 < pid <= 0xffffffff and FILETIME.fullmatch(creation_filetime) and 0 < session <= 0xffffffff,
            "invalid expected process identity")
    require(re.fullmatch(r"[a-f0-9]{64}", expected_digest), "invalid expected executable digest")
    native, window = load_tools(candidate, subject_sha256)
    api = native["_api"]()
    with observation_handle(api, pid) as handle:
        class Witness:
            def _facts(self):
                facts = native["handle_facts"](api, handle)
                require(facts["pid"] == pid and facts["creationFiletime"] == creation_filetime,
                        "observed process generation differs")
                require(facts["exited"] is False, "original process exited")
                return facts

        observer = Witness()
        observer._facts()
        require(process_image(api, handle) == executable, "observed process executable differs")
        file_identity = executable_facts(executable, expected_digest)
        identity = window["bind_visible_window"](observer)
        require(identity["session"] == session, "observed process session differs from expected")
        require(process_image(api, handle) == executable, "observed process executable changed")
        require(executable_facts(executable, expected_digest) == file_identity, "observed executable object changed")
        window["revalidate_visible_window"](observer, identity)
        return {"identity": identity, "image": str(executable), "executableSha256": expected_digest}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("subject_sha256")
    parser.add_argument("pid", type=int)
    parser.add_argument("creation_filetime")
    parser.add_argument("session", type=int)
    parser.add_argument("executable", type=Path)
    parser.add_argument("expected_digest")
    args = parser.parse_args()
    print(json.dumps(inspect(**vars(args)), sort_keys=True))


if __name__ == "__main__":
    main()
