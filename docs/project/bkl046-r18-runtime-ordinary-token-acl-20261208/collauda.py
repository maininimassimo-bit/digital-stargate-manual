"""Exercise Windows access checks on R18 dependencies without mutating them."""
from collections import Counter
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile

RUNTIME = Path(r"C:\Program Files\DSG-MARS-v12-Signer")
BASE = Path("O:/BKL046-API-probe-R4-Runtime-Journal-R18-20261208")
MANIFEST = "c8a2ab05a96dc62fc51630be437a715b0a8cd20a22eefbc599a0cfbacc65246b"
SUPPORT = Path("O:/BKL046-API-probe-R4-Custodia-Avvio-R18-20261208/release_custody.py")
SUPPORT_SHA = "4445af66551a9986cc6cf50af049b63519e9f2fdea2a7054b032e77e553750cd"
FIXTURE = Path("O:/BKL046-API-probe-R4-Attestazioni-Journal-R18-20261208")

DIRECTORY_RIGHTS = {
    "list": 1, "readAttributes": 0x80, "addFile": 2, "addDirectory": 4,
    "deleteChild": 0x40, "writeAttributes": 0x100, "delete": 0x10000,
    "writeDacl": 0x40000, "writeOwner": 0x80000,
}
FILE_RIGHTS = {
    "readData": 1, "readAttributes": 0x80, "writeData": 2, "appendData": 4,
    "writeEa": 0x10, "writeAttributes": 0x100, "delete": 0x10000,
    "writeDacl": 0x40000, "writeOwner": 0x80000,
}


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def digest(raw):
    return sha256(raw).hexdigest()


def exact(path, sha):
    raw = path.read_bytes()
    require(digest(raw) == sha, f"Source pin {path.name}")
    return raw


def bind(dll, name, args, restype):
    fn = getattr(dll, name)
    fn.argtypes = args
    fn.restype = restype
    return fn


def token_info():
    kernel = ct.WinDLL("kernel32", use_last_error=True)
    advapi = ct.WinDLL("advapi32", use_last_error=True)
    current = bind(kernel, "GetCurrentProcess", [], w.HANDLE)
    close = bind(kernel, "CloseHandle", [w.HANDLE], w.BOOL)
    open_token = bind(advapi, "OpenProcessToken", [w.HANDLE, w.DWORD, ct.POINTER(w.HANDLE)], w.BOOL)
    get = bind(advapi, "GetTokenInformation", [w.HANDLE, ct.c_int, ct.c_void_p, w.DWORD,
                                              ct.POINTER(w.DWORD)], w.BOOL)
    sid_length = bind(advapi, "GetSidSubAuthorityCount", [ct.c_void_p], ct.POINTER(ct.c_ubyte))
    subauth = bind(advapi, "GetSidSubAuthority", [ct.c_void_p, w.DWORD], ct.POINTER(w.DWORD))
    token = w.HANDLE()
    if not open_token(current(), 8, ct.byref(token)):
        raise ct.WinError(ct.get_last_error())
    try:
        elevation, length = w.DWORD(), w.DWORD()
        if not get(token, 20, ct.byref(elevation), ct.sizeof(elevation), ct.byref(length)):
            raise ct.WinError(ct.get_last_error())
        get(token, 25, None, 0, ct.byref(length))
        require(length.value > 0, "Integrity label length")
        data = ct.create_string_buffer(length.value)
        if not get(token, 25, data, ct.sizeof(data), ct.byref(length)):
            raise ct.WinError(ct.get_last_error())
        label = ct.cast(data, ct.POINTER(ct.c_void_p)).contents.value
        count = sid_length(label).contents.value
        rid = subauth(label, count - 1).contents.value
        require(rid == 0x2000 and elevation.value == 0, "Expected ordinary medium-integrity token")
        return {"integrityRid": rid, "elevated": False}
    finally:
        if not close(token):
            raise ct.WinError(ct.get_last_error())


def open_right(api, path, right, directory=False):
    # OPEN_EXISTING and share read/write/delete. No write operation or deletion follows.
    try:
        handle = api.open(path, right, 7, 0x02000000 if directory else 0)
    except OSError as error:
        return error.winerror
    else:
        if not api.close_handle(handle):
            raise ct.WinError(ct.get_last_error())
        return 0


def probe(api, path, directory=False):
    rights = DIRECTORY_RIGHTS if directory else FILE_RIGHTS
    return {name: open_right(api, path, mask, directory) for name, mask in rights.items()}


def totals(rows):
    return {name: dict(sorted(Counter(str(row[name]) for row in rows).items()))
            for name in rows[0]}


def ordinary_probes(api, local):
    with tempfile.TemporaryDirectory(prefix="replica-", dir=local) as folder:
        scratch = Path(folder).resolve()
        require(scratch.parent == local, "Scratch containment")
        sample = scratch / "sample.bin"
        sample.write_bytes(b"acl-positive-control")
        allowed = probe(api, scratch, True)
        require(allowed["addFile"] == 0 and allowed["addDirectory"] == 0, "Positive create control")
        require(probe(api, sample)["writeData"] == 0, "Positive write control")
        return {"addFile": allowed["addFile"], "addDirectory": allowed["addDirectory"],
                "writeData": probe(api, sample)["writeData"]}


def main():
    require(os.environ.get("COMPUTERNAME", "").upper() == "DSG-SHARED", "Wrong host")
    token = token_info()
    ns = {"__name__": "pinned_release_file_reader"}
    exec(compile(exact(SUPPORT, SUPPORT_SHA), str(SUPPORT), "exec"), ns)
    api = ns["WindowsFiles"]()
    catalog = json.loads(exact(BASE / "runtime.json", MANIFEST))["files"]
    require(len(catalog) == 782, "Catalog size")
    paths = [RUNTIME / name for name in catalog]
    directory_set = {p for file in paths for p in file.parents if p.is_relative_to(RUNTIME)}
    dirs = sorted(directory_set, key=lambda p: p.as_posix().lower())
    require(all(p.resolve(strict=True) == p for p in paths + dirs), "Resolved path")
    dir_rows = [probe(api, path, True) for path in dirs]
    file_rows = [probe(api, path) for path in paths]
    ancestors = {path.name or str(path): probe(api, path, True) for path in reversed(RUNTIME.parents)}
    fixture = {
        "directory": probe(api, FIXTURE, True),
        "sources": totals([probe(api, FIXTURE / name) for name in ("autorita.cjs", "collauda.cjs", "prepara.py")]),
    }
    read = {"list", "readData", "readAttributes"}
    for rows in (dir_rows, file_rows):
        require(all(all(code == 0 for name, code in row.items() if name in read) for row in rows),
                "Installed read coverage")
    write_or_admin_allowed = sum(any(code == 0 for name, code in row.items() if name not in read)
                                 for rows in (dir_rows, file_rows) for row in rows)
    other_errors = sum(code not in (0, 5) for rows in (dir_rows, file_rows)
                       for row in rows for code in row.values())
    require(fixture["directory"]["addFile"] == 0 and fixture["sources"]["writeData"] == {"0": 3},
            "Scratch fixture access changed")
    print(json.dumps(dict(schema="BKL046_R18_RUNTIME_ORDINARY_TOKEN_NTFS_ACCESS_V1",
                          host=os.environ["COMPUTERNAME"], token=token,
                          runtimeManifestSha256=MANIFEST, runtimeFiles=len(paths), runtimeDirectories=len(dirs),
                          runtimeFileAccess=totals(file_rows), runtimeDirectoryAccess=totals(dir_rows),
                          installedObjectsWithWriteOrAdminAccess=write_or_admin_allowed,
                          unexpectedInstalledErrorCodes=other_errors, installedAncestors=ancestors,
                          writableFixture=fixture, positiveControl=ordinary_probes(api, Path(__file__).resolve().parent),
                          installedPathsMutated=False, canonicalRegistryAccesses=0, nativeAdmissionRequested=False,
                          pixInsightStarted=False, serviceTokenQualified=False, productionQualified=False),
                     sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
