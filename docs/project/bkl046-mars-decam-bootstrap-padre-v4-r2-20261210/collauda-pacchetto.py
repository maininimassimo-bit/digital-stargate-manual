"""Verify the frozen scientific parent and exercise its staged process owner."""

import ctypes as ct
from ctypes import wintypes as w
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parent
MANIFEST_SHA = "3b84a09a9a67dff97636934824b3b867f30a547b6fdd03e02e6688b075c63d8e"
ARCHIVE_SHA = "85a11495ccd3786afb3c33d01ad3270541d245e1bac122d392f846b2cb60fc7a"


def verify_owner(staged, numerical):
    sys.path[:0] = [str(staged), str(numerical)]
    try:
        from proprietario import owner_type, pixinsight_owner
        from tentativo import pixinsight_owner as selected_owner

        assert selected_owner is pixinsight_owner
        cls, original = owner_type()
        assert issubclass(cls, original["OwnedProcess"]) and hasattr(cls, "creation_entered")
        image = Path(sys.executable)
        with image.open("rb") as stream:
            digest = file_digest(stream, "sha256").hexdigest()
        session = w.DWORD()
        access = runpy.run_path(str(staged / "accesso.py"))
        assert access["process_session"](os.getpid(), ct.byref(session)) and session.value > 0
        owner = cls(image=image, image_sha256=digest, session=session.value, assert_live=lambda: True)
        assert not owner.creation_entered
        try:
            child = owner.launch((str(image), "-I", "-S", "-B", "-c", "import time; time.sleep(20)"),
                                 cwd=staged, env=dict(os.environ), stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL)
            assert owner.creation_entered and child is owner.child and owner.observe()["pid"] == child.pid
            sid = ct.c_void_p()
            assert access["parse_sid"](access["OPERATOR_SID"], ct.byref(sid))
            try:
                service_sid = ct.string_at(sid, access["sid_length"](sid))
            finally:
                access["free"](sid)
            from contextlib import ExitStack
            with ExitStack() as stack:
                handle = access["open_process"](access["QUERY_AND_WAIT"] | access["READ_CONTROL"], False, child.pid)
                assert handle
                stack.callback(access["close_handle"], handle)
                _, acl = access["read_acl"](handle, stack)
                assert [row for row in acl if row[3] == service_sid] == [(0, 0, access["QUERY_AND_WAIT"], service_sid)]
        finally:
            if owner.child is not None and owner.child.poll() is None:
                owner.child.kill()
                owner.child.wait(timeout=5)
    finally:
        sys.path.remove(str(staged))
        sys.path.remove(str(numerical))


def main():
    bootstrap = runpy.run_path(str(ROOT / "bootstrap.py"))
    manifest, archive = bootstrap["verified_material"]({"launcherSha256": MANIFEST_SHA})
    assert sha256(archive).hexdigest() == ARCHIVE_SHA
    with TemporaryDirectory(prefix="decam-parent-r2-test-", dir="O:/") as directory:
        root = Path(directory)
        staged = root / "stage"
        count = bootstrap["stage"](staged, manifest, archive)
        verify_owner(staged, bootstrap["NUMERICAL"])
        engine = runpy.run_path(str(ROOT / "pacchetto.py"))["freeze"]
        recreated_zip = root / "launcher-sorgenti.zip"
        recreated_manifest = root / "manifest-candidato.json"
        engine.__globals__.update(ARCHIVE=recreated_zip, MANIFEST=recreated_manifest)
        assert engine() == MANIFEST_SHA and recreated_zip.read_bytes() == archive
        assert recreated_manifest.read_bytes() == (ROOT / "manifest-candidato.json").read_bytes()
    print(json.dumps({"archiveSha256": ARCHIVE_SHA, "manifestSha256": MANIFEST_SHA, "memberCount": len(manifest["members"]),
                      "stagedFiles": count, "parentLoadsNewOwner": True, "creationEnteredPreserved": True,
                      "windowsChildAccessVerified": True, "installedFileCount": len(manifest["installedReferences"]),
                      "numericalFileCount": manifest["numericalRuntime"]["fileCount"], "identicalRebuild": True,
                      "canonicalAdmissionRequested": False, "pixInsightStarted": False}, indent=2))


if __name__ == "__main__":
    main()
