"""Preserve signed capture and close bytes with ordinary Windows handles."""
from contextlib import ExitStack
import ctypes as c
from ctypes import wintypes as w
from hashlib import sha256
import json
import msvcrt
import os
from pathlib import Path
import re
import stat
import sys

kernel = c.WinDLL("kernel32", use_last_error=True)
kernel.CreateFileW.argtypes = [w.LPCWSTR,w.DWORD,w.DWORD,c.c_void_p,w.DWORD,w.DWORD,w.HANDLE]
kernel.CreateFileW.restype = w.HANDLE
kernel.CloseHandle.argtypes = [w.HANDLE]
kernel.CloseHandle.restype = w.BOOL
kernel.GetFinalPathNameByHandleW.argtypes = [w.HANDLE,w.LPWSTR,w.DWORD,w.DWORD]
kernel.GetFinalPathNameByHandleW.restype = w.DWORD
HEX = re.compile(r"[a-f0-9]{64}")
JOURNAL = {"commands.jsonl", "parent-stdout.bin", "parent-stderr.bin", "parent-exit.json"}
JOURNAL_CAP = 64 * 1024 * 1024
MEMBERS = {
    "capture": {"manifest.json","packet.bin","console.bin","frame.bin",
                "windowBinding.bin","resultReceipt.bin","request.bin"},
    "close": {"manifest.json","packet.bin","beforeFrame.bin","action.bin","afterState.bin","request.bin"},
}


def require(ok, code):
    if not ok:
        raise ValueError(code)


def receive():
    raw = sys.stdin.buffer.readline(16385)
    require(0 < len(raw) <= 16384 and raw.endswith(b"\n"), "HOLD_INPUT")
    return raw, json.loads(raw)


def stable_path(path, handle):
    final = c.create_unicode_buffer(32768)
    count = kernel.GetFinalPathNameByHandleW(handle,final,len(final),0)
    require(0 < count < len(final), "HOLD_HANDLE_PATH")
    actual = final.value.removeprefix("\\\\?\\")
    require(os.path.normcase(actual) == os.path.normcase(str(path)), "HOLD_PATH_ALIAS")


def obtain(path, directory, stack):
    before = path.lstat()
    require(not (getattr(before,"st_file_attributes",0) & 0x400), "HOLD_REPARSE")
    require(stat.S_ISDIR(before.st_mode) if directory else
        stat.S_ISREG(before.st_mode) and before.st_nlink == 1, "HOLD_TYPE")
    flags = 0x02200000 if directory else 0x00200080
    # Directory metadata may be read or written. Prevent renaming the directory.
    # A member handle permits other readers and denies writers and deletion.
    handle = kernel.CreateFileW(str(path),0x80000000,3 if directory else 1,None,3,flags,None)
    if handle == c.c_void_p(-1).value:
        raise c.WinError(c.get_last_error())
    if directory:
        stack.callback(kernel.CloseHandle,handle)
        stable_path(path,handle)
        return path
    try:
        stable_path(path,handle)
        descriptor = msvcrt.open_osfhandle(handle,os.O_RDONLY | os.O_BINARY)
    except BaseException:
        kernel.CloseHandle(handle)
        raise
    stream = stack.enter_context(os.fdopen(descriptor,"rb"))
    after = os.fstat(descriptor)
    require((before.st_dev,before.st_ino,before.st_birthtime_ns)==
        (after.st_dev,after.st_ino,after.st_birthtime_ns), "HOLD_MEMBER_IDENTITY")
    return stream


def node_identity(info):
    # libuv exposes the low 32 bits of the Windows volume serial.
    return list(map(str, (info.st_dev & 0xFFFFFFFF, info.st_ino, info.st_birthtime_ns)))


def inspect(stream, entry):
    initial = os.fstat(stream.fileno())
    require(initial.st_size == entry["byteLength"] and initial.st_nlink == 1, "HOLD_MEMBER_LENGTH")
    if "identity" in entry:
        require(node_identity(initial) == entry["identity"], "HOLD_JOURNAL_IDENTITY")
    stream.seek(0)
    digest = sha256()
    for block in iter(lambda:stream.read(1_048_576),b""):
        digest.update(block)
    require(digest.hexdigest() == entry["sha256"], "HOLD_MEMBER_SHA256")


def open_scope(request, stack):
    require(type(request) is dict and set(request)=={"execution","bundles","journal"}, "HOLD_REQUEST")
    root = Path(request["execution"])
    require(root.is_absolute() and root.drive.casefold()=="o:" and root.resolve(strict=True)==root,
        "HOLD_ROOT")
    root = obtain(root,True,stack)
    evidence = obtain(root/"graphical-evidence",True,stack)
    buckets = request["bundles"]
    require(type(buckets) is dict and set(buckets)==set(MEMBERS), "HOLD_SCOPE")
    streams = []
    directories = {evidence:set(MEMBERS)}
    for kind, allowed in MEMBERS.items():
        directory = obtain(evidence/kind,True,stack)
        directories[directory] = allowed
        entries = buckets[kind]
        require(type(entries) is dict and set(entries)==allowed, "HOLD_MEMBERS")
        for name, row in entries.items():
            require(set(row)=={"byteLength","sha256"} and type(row["byteLength"]) is int and
                0 < row["byteLength"] <= 16_777_216 and HEX.fullmatch(row["sha256"]),
                "HOLD_MEMBER_PIN")
            stream = obtain(directory/name,False,stack)
            streams.append((stream,row))
    journal = request["journal"]
    require(type(journal) is dict and set(journal) == {"directoryIdentity", "files"} and
            node_identity(root.lstat()) == journal["directoryIdentity"], "HOLD_JOURNAL_DIRECTORY")
    files = journal["files"]
    require(type(files) is dict and set(files) == JOURNAL, "HOLD_JOURNAL_SCOPE")
    total = 0
    for name in sorted(JOURNAL):
        row = files[name]
        require(type(row) is dict and set(row) == {"byteLength", "sha256", "identity"} and
                type(row["byteLength"]) is int and 0 <= row["byteLength"] <= JOURNAL_CAP and
                type(row["sha256"]) is str and HEX.fullmatch(row["sha256"]) and
                type(row["identity"]) is list and len(row["identity"]) == 3 and
                all(type(t) is str and re.fullmatch(r"[0-9]{1,24}", t) for t in row["identity"]),
                "HOLD_JOURNAL_PIN")
        total += row["byteLength"]
        require(total <= JOURNAL_CAP, "HOLD_JOURNAL_BUDGET")
        stream = obtain(root/name,False,stack)
        streams.append((stream,row))
    require(0 < files["parent-exit.json"]["byteLength"] <= 512, "HOLD_JOURNAL_EXIT")
    return directories,streams


def reread(directories,streams):
    for directory, names in directories.items():
        require({entry.name for entry in directory.iterdir()}==names,"HOLD_DIRECTORY_CHANGED")
    for stream,row in streams:
        inspect(stream,row)


def emit(value):
    print(json.dumps(value,separators=(",",":")),flush=True)


def main():
    raw, request = receive()
    digest = sha256(raw[:-1]).hexdigest()
    with ExitStack() as stack:
        directories,streams = open_scope(request,stack)
        reread(directories,streams)
        emit({"status":"HELD","requestSha256":digest,"files":len(streams)})
        for line in iter(lambda:sys.stdin.buffer.readline(1025),b""):
            require(len(line) <= 1024 and line.endswith(b"\n"), "HOLD_COMMAND")
            command = json.loads(line)
            require(type(command) is dict and set(command)=={"check"} and HEX.fullmatch(command["check"]),
                "HOLD_COMMAND")
            reread(directories,streams)
            emit({"status":"HELD","requestSha256":digest,"files":len(streams),"check":command["check"]})
    emit({"status":"CLOSED","requestSha256":digest})


if __name__ == "__main__":
    main()
