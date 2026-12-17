"""Qualify a fresh NTFS generation with explicit DACLs at object creation."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, ExitStack
import ctypes as c
from ctypes import wintypes as w
from hashlib import sha256
import json
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
import uuid


HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parent
ACL = Path(r"O:\BKL046-R18-R2-Custodia-ACL-Token-Ristretti-20261209\collauda.py")
PUBLISH = WORKSPACE / "BKL046-051-R4-Pubblica-Per-Handle-20261209/pubblica.py"
CUSTODY = WORKSPACE / "BKL046-051-R4-Custodia-Archivio-20261209/custodia.py"
INVALID = c.c_void_p(-1).value


class SecurityAttributes(c.Structure):
    _fields_ = [("length", w.DWORD), ("descriptor", c.c_void_p), ("inheritHandle", w.BOOL)]


def pinned(path, digest):
    if sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Frozen module differs: {path.name}")
    return runpy.run_path(str(path))


@contextmanager
def attributes(acl, owner, writer, client, directory):
    flags = "OICI" if directory else ""
    sddl = f"D:P(A;{flags};FA;;;{owner})(A;{flags};RC;;;OW)(A;{flags};0x1301BF;;;{writer})(A;{flags};0x1200A9;;;{client})"
    descriptor = c.c_void_p()
    acl["must"](acl["sddl"](sddl, 1, c.byref(descriptor), None))
    try:
        yield SecurityAttributes(c.sizeof(SecurityAttributes), descriptor, False)
    finally:
        acl["free"](descriptor)


def opened(acl, path, right, share, creation=3, security=None):
    value = acl["create_file"](str(path), right, share, security, creation, 0x00200000 if creation == 1 else 0x02200000, None)
    if value == INVALID:
        raise c.WinError(c.get_last_error())
    return value


def check_access(acl, path, client, directory=False):
    rights = (1, 2, 4, 64 if directory else 0x100, 0x10000, 0x40000, 0x80000)
    results = []
    with acl["role"](client):
        for right in rights:
            try:
                handle = opened(acl, path, right, 7)
            except OSError as error:
                results.append(error.winerror)
            else:
                acl["must"](acl["close"](handle))
                results.append(0)
    if results != [0, 5, 5, 5, 5, 5, 5]:
        raise ValueError(f"Unexpected client opens: {results}")
    return results


def main():
    acl = pinned(ACL, "a8f8035a223cdcf9fdc84d824dbb500f0d647ae9d365f710d953d11adf4408ce")
    guard = pinned(CUSTODY, "b01b34f8dd853d7cba6da10d595618ee98fa9f98d77d7bb53d8d3a8f496a67dd")
    rename = pinned(PUBLISH, "c9a58412dc6a74005c6959d712d93aea9bcb8ada30b96371d3119cc0572e07bf")["rename"]
    if not acl["unprivileged"]() or "R4".encode("utf-16-le") != b"R\x004\x00":
        raise ValueError("Unexpected token or codec")
    directory_create = acl["bind"](acl["K"], "CreateDirectoryW", w.BOOL, w.LPCWSTR, c.POINTER(SecurityAttributes))
    owner = acl["owner_sid"]()
    unique = 10000 + (uuid.uuid4().int % 10**8)*2
    writer, reader = (f"S-1-5-21-18533652-32417123-44882915-{unique+offset}" for offset in range(2))
    observer = guard["load_observer"]()
    types, _, _, _ = observer["inputs"]()
    api = types["WindowsFiles"]()
    payload = b"fresh fixture generation"
    with TemporaryDirectory(prefix="replica-r4-controllo-creazione-", dir=HERE) as name,             ThreadPoolExecutor(max_workers=1) as pool, ExitStack() as held:
        base = Path(name)
        generation = base / "generation"
        temporary = generation / "pending.json"
        destination = generation / "descriptor.json"
        with attributes(acl, owner, writer, reader, True) as directory_security,                 attributes(acl, owner, writer, reader, False) as file_security:
            acl["must"](directory_create(str(generation), c.byref(directory_security)))
            acl["verify_dacl"](generation, directory_security.descriptor, owner)
            parents = guard["hold_directories"](api, types, held, generation)
            before = tuple(map(api.identity, parents))
            initial_directory = pool.submit(check_access, acl, generation, reader, True).result()
            try:
                acl["must"](directory_create(str(generation), c.byref(directory_security)))
            except OSError as error:
                if error.winerror != 183:
                    raise
            else:
                raise ValueError("CREATE directory replaced the prior instance")
            with acl["role"](writer):
                try:
                    refused = opened(acl, temporary, 0xC0010000, 1, 1, c.byref(file_security))
                except OSError as error:
                    if error.winerror != 5:
                        raise
                else:
                    acl["must"](acl["close"](refused))
                    raise ValueError("Unexpected restricted initial ACL creation")
            if temporary.exists():
                raise ValueError("Restricted creation failure left an object")
            created = opened(acl, temporary, 0xC0010000, 1, 1, c.byref(file_security))
            try:
                initial_file = pool.submit(check_access, acl, temporary, reader).result()
                original_stage_id = api.identity(created)
            finally:
                acl["must"](acl["close"](created))
            acl["verify_dacl"](temporary, file_security.descriptor, owner)
            with acl["role"](writer):
                fd = opened(acl, temporary, 0xC0010000, 1)
                try:
                    if api.identity(fd) != original_stage_id:
                        raise ValueError("Bootstrap stage identity changed")
                    acl["write"](fd, payload)
                    stage_id = api.identity(fd)
                    if tuple(map(api.identity, parents)) != before or destination.exists():
                        raise ValueError("Custody or new-leaf boundary differs")
                    rename(api, fd, destination, False)
                    if api.identity(fd) != stage_id:
                        raise ValueError("Published file identity changed")
                finally:
                    acl["must"](acl["close"](fd))
            acl["verify_dacl"](destination, file_security.descriptor, owner)
            with api.reader(destination) as (read_handle, stream):
                if api.identity(read_handle) != stage_id or stream.read() != payload:
                    raise ValueError("Published bytes or identity differ")
            final_file = pool.submit(check_access, acl, destination, reader).result()
            with acl["role"](writer):
                try:
                    duplicate = opened(acl, destination, 2, 7, 1, c.byref(file_security))
                except OSError as error:
                    if error.winerror != 80:
                        raise
                else:
                    acl["must"](acl["close"](duplicate))
                    raise ValueError("CREATE_NEW replaced the prior instance")
            if temporary.exists() or destination.read_bytes() != payload:
                raise ValueError("Fixture collision changed destination")
    return {"schema": "BKL046_051_R4_FRESH_PROTECTION_NTFS_FIXTURE_V1",
            "directoryReadbackMatched": True, "fileDaclReadbackMatched": True, "directoryCollisionWin32": 183,
            "fileCollisionWin32": 80, "restrictedExplicitCreationWin32": 5, "bootstrapCreatedProtected": True, "restrictedWriterWroteAndRenamed": True,
            "clientAtDirectoryCreation": initial_directory, "clientAtFileCreation": initial_file,
            "clientAfterPublication": final_file, "nativePixInsightExecutions": 0,
            "canonicalWritten": False, "admissionRequested": False}


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True))