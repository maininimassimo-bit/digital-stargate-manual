"""Measure the limits of an NTFS sharing check after a replica DACL change."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import ctypes
from hashlib import sha256
import json
from pathlib import Path
import runpy
import tempfile
import uuid


HERE = Path(__file__).resolve().parent
HELPER = Path(r"O:\BKL046-R18-R2-Custodia-ACL-Token-Ristretti-20261209\collauda.py")
PIN = "a8f8035a223cdcf9fdc84d824dbb500f0d647ae9d365f710d953d11adf4408ce"
FULL = 0x1F01FF
READ = 0x1200A9
FILE_RIGHTS = {"readData": 1, "writeData": 2, "appendData": 4, "writeAttributes": 0x100,
               "delete": 0x10000, "writeDacl": 0x40000, "writeOwner": 0x80000}
DIR_RIGHTS = {"list": 1, "addFile": 2, "addDirectory": 4, "deleteChild": 64,
              "writeAttributes": 0x100, "delete": 0x10000, "writeDacl": 0x40000, "writeOwner": 0x80000}


@contextmanager
def opened(api, path, mask, share):
    handle = api["create_file"](str(path), mask, share, None, 3, 0x02200000, None)
    if handle == ctypes.c_void_p(-1).value:
        error = ctypes.get_last_error()
        yield error
        return
    try:
        yield 0
    finally:
        api["must"](api["close"](handle))


def test(api, path, rights, owner, writer, client, pool):
    results = {}
    for label, mask in rights.items():
        api["protect"](path, owner, writer, client, (FULL, FULL))
        with api["role"](client):
            with opened(api, path, mask, 7) as before:
                if before != 0:
                    raise ValueError(f"Old handle could not be opened: {label}: {before}")
                # Temporarily revert only by using another thread. This keeps
                # the old handle live and never exercises its write rights.

                def seal_and_read():
                    api["protect"](path, owner, writer, client, (FULL, READ))
                    with opened(api, path, 1, 1) as status:
                        return status

                sharing = pool.submit(seal_and_read).result()
                with opened(api, path, mask, 7) as current:
                    if current != (0 if mask == 1 else 5):
                        raise ValueError(f"New access differs after protection: {label}: {current}")
        with opened(api, path, 1, 1) as released:
            if sharing not in (0, 32) or released != 0:
                raise ValueError(f"Unexpected sharing result: {label}: {sharing}, {released}")
        results[label] = {"openBeforeSeal": before, "newOpenDuringSeal": current,
                          "shareReadWhileOldHandleLive": sharing, "shareReadAfterClose": released}
    return results


def main():
    if sha256(HELPER.read_bytes()).hexdigest() != PIN:
        raise ValueError("Frozen token fixture differs")
    api = runpy.run_path(str(HELPER))
    if not api["unprivileged"]():
        raise ValueError("An ordinary setup token is required")
    owner = api["owner_sid"]()
    unique = 10000 + (uuid.uuid4().int % 10**8)*2
    writer, client = (f"S-1-5-21-18533652-32417123-44882915-{unique+offset}" for offset in range(2))
    with tempfile.TemporaryDirectory(prefix="replica-r4-vecchi-handle-", dir=HERE) as name:
        current = Path(name) / "replica"
        current.mkdir()
        target, directory = current / "record.json", current / "client"
        target.write_bytes(b"fixture bytes")
        directory.mkdir()
        with ThreadPoolExecutor(max_workers=1) as pool:
            pool.submit(lambda: None).result()
            file_result = test(api, target, FILE_RIGHTS, owner, writer, client, pool)
            directory_result = test(api, directory, DIR_RIGHTS, owner, writer, client, pool)
        if target.read_bytes() != b"fixture bytes" or list(directory.iterdir()):
            raise ValueError("Access observation changed a fixture object")
    return {"schema": "BKL046_051_R4_PREEXISTING_HANDLE_SHARING_FIXTURE_V1",
            "host": "DSG-SHARED", "file": file_result, "directory": directory_result,
            "preexistingWriteRightsExercised": False, "permanentAclChanged": False,
            "productionSecurityQualified": False, "admissionRequested": False}


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True))