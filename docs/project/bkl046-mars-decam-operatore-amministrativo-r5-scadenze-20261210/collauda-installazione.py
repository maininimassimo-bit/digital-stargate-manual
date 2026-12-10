from contextlib import ExitStack
import ctypes as ct
from ctypes import wintypes as w
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).parent
API = runpy.run_path(str(ROOT/"installa-inattivo.py"))
PACKAGE = API["PACKAGE"]
SHIP = runpy.run_path(str(API["DELIVERY"]))
SCM = runpy.run_path(str(API["SCM"]))
ACCESS = runpy.run_path(str(PACKAGE/"accesso.py"))
WIN = runpy.run_path(str(ROOT.parent/"BKL046-MARS-DECam-Accesso-Processi-SCM-V4-20261210/collauda.py"))
CONTROL = runpy.run_path(str(PACKAGE/"controllo.py"))


def refusal(expected, operation):
    try:
        operation()
    except ValueError as error:
        assert str(error) == expected
    else:
        raise AssertionError(expected)


def access_matrix(root, reader_sid):
    with ExitStack() as stack:
        handle, _ = stack.enter_context(SHIP["retained"](root))
        pointer = ct.c_void_p()
        assert ACCESS["parse_sid"](reader_sid, ct.byref(pointer))
        stack.callback(ACCESS["free"], pointer)
        token = WIN["restrictive_token"](stack, pointer)
        descriptor = ct.c_void_p()
        ACCESS["error_code"](ACCESS["get_info"](handle, 1, 7, None, None, None, None, ct.byref(descriptor)))
        stack.callback(ACCESS["free"], descriptor)
        check = ACCESS["api"](ACCESS["security"], "AccessCheck", [
            ct.c_void_p, w.HANDLE, w.DWORD, ct.POINTER(WIN["GenericMapping"]), ct.c_void_p,
            ct.POINTER(w.DWORD), ct.POINTER(w.DWORD), ct.POINTER(w.BOOL),
        ], w.BOOL)
        mapping = WIN["GenericMapping"](0x120089, 0x120116, 0x1200a0, 0x1f01ff)

        def allowed(want):
            buffer = ct.create_string_buffer(1024)
            size, granted, accepted = w.DWORD(len(buffer)), w.DWORD(), w.BOOL()
            assert check(descriptor, token, want, ct.byref(mapping), buffer, ct.byref(size),
                         ct.byref(granted), ct.byref(accepted))
            return bool(accepted.value) and granted.value == want

        assert allowed(0x1200a9)
        assert not any(allowed(access) for access in (2, 4, 0x10000, 0x40000, 0x80000))


def main():
    owner, = sys.argv[1:]
    fixture_principal = "S-1-5-21-1-2-3-43127"
    material, runtime = API["material"]()
    with SCM["opened"]() as service, TemporaryDirectory(prefix="decam-r5-install-") as work:
        original = API["commissioning"](SCM, service)
        base = Path(work).resolve()
        target, failed = base/"valid", base/"failed"
        def make(path):
            API["create_protected"](path, owner, fixture_principal)
        def verify(path):
            assert CONTROL["load_manifest"](path/"runtime") == runtime
            assert not (path/"requests").exists()
            assert not (path/"credentials").exists()
            access_matrix(path, fixture_principal)
        def commissioning():
            assert SCM["snapshot"](service) == original
        with SHIP["retained"](base) as (_, verify_parent):
            API["install"](target, material, make_root=make, check_stage=verify, verify_parent=verify_parent,
                           verify_commissioning=commissioning)
            refusal("DECAM_SCM_INSTALL_ALREADY_EXISTS", lambda: API["install"](
                target, material, make_root=make, check_stage=verify, verify_parent=verify_parent,
                verify_commissioning=commissioning))
            def failed_verification(path):
                assert CONTROL["load_manifest"](path/"runtime") == runtime
                raise ValueError("STAGE_REFUSED")
            refusal("STAGE_REFUSED", lambda: API["install"](
                failed, material, make_root=make, check_stage=failed_verification, verify_parent=verify_parent,
                verify_commissioning=commissioning))
            assert [leaf.name for leaf in base.iterdir()] == ["valid"]
            refusal("DECAM_SCM_INSTALL_ADMIN_CONTEXT", lambda: API["main"]())
            deployed=SHIP["verify_installation"](target)
            assert deployed["dispatcher.py"]=="d53450dd12fdb556242df291fdc424896d4fb700083c31cd8c9c3136eb62886c"
            for name in ("manifest-installazione.json","dispatcher.py","budget-nativo.json"):
                item=target/name
                approved=item.read_bytes()
                try:
                    prior=(ROOT.parent/"BKL046-MARS-DECam-Pacchetto-SCM-V4-R5-20261210"/name)
                    item.write_bytes(prior.read_bytes() if prior.is_file() else approved+b" ")
                    refusal("DECAM_SCM_DELIVERY_DEPENDENCY", lambda: SHIP["verify_installation"](target))
                finally:
                    item.write_bytes(approved)
        commissioning()
    print(json.dumps({"runtimeMembers":len(runtime["files"]), "installedFilesInReplica":len(material),
                      "historicalManifestAndDispatcherRefused":True, "alteredNativeBudgetRefused":True,
                      "actualProtectedNtfsReplica":True, "restrictedReadAllowed":True,
                      "restrictedCreationDeletionAndAclChangesDenied":True, "existingInstallRefused":True,
                      "failedVerificationNotPublished":True, "ordinaryTokenRefused":True,
                      "commissioningServiceUnchanged":True, "productionInstalled":False,
                      "serviceStarted":False, "admissionRequested":False},indent=2))


if __name__ == "__main__":
    main()
