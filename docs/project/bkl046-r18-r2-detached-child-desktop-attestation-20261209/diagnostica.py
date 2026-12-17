"""Exercise child station attestation on two temporary inactive desktops."""
import ctypes as c
from ctypes import wintypes as w
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import shutil
import sys
import tempfile


ROOT = Path(__file__).parent
PAIR = Path("O:/BKL046-R18-R2-Diagnosi-Permessi-Desktop-20261209/diagnostica.py")
MINIMAL = Path("O:/BKL046-R18-R2-Diagnosi-Eseguibile-Minimo-v2-20261209/diagnostica.py")
AUTHORITY = "e03beb5dcc66239778059dc5e695051aabacc0b67536cc9e11753c1cbb2175ce"


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def execute(path, raw):
    scope = dict(__file__=str(path), __name__="desktop_identity_fixture")
    exec(compile(raw, str(path), "exec"), scope)
    return scope


def main(output):
    plan = json.loads(pinned(ROOT / "protocollo.json", AUTHORITY))
    pair = execute(PAIR, pinned(PAIR, plan["desktopBaseline"]))
    pe = execute(MINIMAL, pinned(MINIMAL, plan["scratchSource"]))
    helper = ROOT / "attesta.py"
    protocol = execute(helper, pinned(helper, plan["attestation"]))
    run_python = protocol["load_stdio"]()
    scope = pair["load_baseline"](plan["loader"])
    api, bind, impl = scope["api"], scope["bind"], scope["impl"]
    must = api["must"]
    manifest = json.loads(scope["verified"](impl["PREVIOUS"] / "runtime.json", impl["PLAN"]["runtimeInventorySha256"]))
    user = c.WinDLL("user32", use_last_error=True, winmode=0x800)
    kernel = api["K"]
    get_station = bind(user, "GetProcessWindowStation", w.HANDLE)
    get_desktop = bind(user, "GetThreadDesktop", w.HANDLE, w.DWORD)
    tid = bind(kernel, "GetCurrentThreadId", w.DWORD)()
    get_info = bind(user, "GetUserObjectInformationW", w.BOOL, w.HANDLE, c.c_int, c.c_void_p, w.DWORD, c.POINTER(w.DWORD))
    open_desktop = bind(user, "OpenDesktopW", w.HANDLE, w.LPCWSTR, w.DWORD, w.BOOL, w.DWORD)
    close_desktop = bind(user, "CloseDesktop", w.BOOL, w.HANDLE)
    set_desktop = bind(user, "SetThreadDesktop", w.BOOL, w.HANDLE)
    create_desktop = bind(user, "CreateDesktopW", w.HANDLE, w.LPCWSTR, w.LPCWSTR, c.c_void_p, w.DWORD, w.DWORD,
                          c.POINTER(pair["SecurityAttributes"]))
    convert = bind(api["A"], "ConvertStringSecurityDescriptorToSecurityDescriptorW", w.BOOL, w.LPCWSTR,
                   w.DWORD, c.POINTER(c.c_void_p), c.POINTER(w.DWORD))
    sess = w.DWORD()
    must(bind(kernel, "ProcessIdToSessionId", w.BOOL, w.DWORD, c.POINTER(w.DWORD))(os.getpid(), c.byref(sess)))
    if sess.value == 0:
        raise RuntimeError("The fixture targets the existing ordinary session")

    def name(handle):
        buffer, length = c.create_unicode_buffer(256), w.DWORD()
        must(get_info(handle, 2, c.byref(buffer), c.sizeof(buffer), c.byref(length)))
        return buffer.value

    owner = api["owner_sid"]()
    role, spare = ("S-1-5-21-18533652-32417123-44882915-" + str(10000+secrets.randbelow(1000000000))
                   for _ in range(2))
    if role == spare:
        raise ValueError("Fixture SID collision")
    station, old_desktop = name(get_station()), get_desktop(tid)
    old_name = name(old_desktop)
    temporary, records = [], []
    try:
        for index in range(2):
            label = "DSGFixture" + secrets.token_hex(16)
            existing = open_desktop(label, 0, False, 0x20000)
            if existing:
                must(close_desktop(existing))
                raise ValueError("Temporary desktop already exists")
            if c.get_last_error() != 2:
                raise c.WinError(c.get_last_error())
            security = c.c_void_p()
            must(convert(f"D:P(A;;0xF01FF;;;{owner})(A;;0xF01FF;;;{role})", 1, c.byref(security), None))
            try:
                attrs = pair["SecurityAttributes"](c.sizeof(pair["SecurityAttributes"]), security, False)
                desk = must(create_desktop(label, None, None, 0, 0x201FF, c.byref(attrs)))
                temporary.append((label, desk))
            finally:
                api["free"](security)
            if name(desk) != label:
                raise ValueError("Temporary desktop identity differs")
            if name(get_desktop(tid)) != old_name:
                must(set_desktop(old_desktop))
        with pe["scratch_directory"](Path(tempfile.gettempdir()).resolve(strict=True)) as work:
            runtime = shutil.copytree(impl["INSTALLED"], work / "python")
            impl["verify_runtime"](runtime, manifest)
            for path in (work, runtime):
                api["protect"](path, owner, role, spare, (0x1200A9, 0x1200A9))
            for _, path in impl["enumerate_runtime"](runtime):
                api["protect"](path, owner, role, spare, (0x1200A9, 0x1200A9))
            for profile, sids in (("control", set()), ("restricted", {role, "S-1-1-0", "S-1-5-32-545"})):
                with scope["restricted"](sids) as token:
                    for index, (desktop, _handle) in enumerate(temporary):
                        result = protocol["attest"](run_python, scope, token, sids, runtime/"python.exe", work,
                                                     work/f"{profile}-{index}", sess.value, station, desktop)
                        if profile == "control" and not result["userObjectsVerified"]:
                            raise RuntimeError("Ordinary positive-control desktop was not verified")
                        records.append(dict(profile=profile, desktopFixture=index, result=result))
            impl["verify_runtime"](runtime, manifest)
    finally:
        if name(get_desktop(tid)) != old_name:
            must(set_desktop(old_desktop))
        for label, handle in reversed(temporary):
            must(close_desktop(handle))
            reopened = open_desktop(label, 0, False, 0x20000)
            if reopened:
                must(close_desktop(reopened))
                raise ValueError("Temporary desktop still exists after cleanup")
            if c.get_last_error() != 2:
                raise c.WinError(c.get_last_error())
    if name(get_station()) != station or name(get_desktop(tid)) != old_name:
        raise ValueError("Caller context differs")
    report = dict(schema=plan["schema"], protocolSha256=AUTHORITY, records=records,
                  retiredFixtureDesktops=len(temporary), nativeExecutions=0, productionQualified=False, signatures=0)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(report, writer, sort_keys=True, indent=2)
        writer.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
