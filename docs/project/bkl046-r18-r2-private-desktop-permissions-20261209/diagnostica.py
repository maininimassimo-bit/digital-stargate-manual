"""Test whether a confined desktop grant alone repairs restricted Windows loading."""
import ctypes as c
from ctypes import wintypes as w
from hashlib import sha256
from pathlib import Path
import json
import secrets
import sys
import tempfile


O = Path("O:/")
ROOT = Path(__file__).parent
LOADER = O / "BKL046-R18-R2-Diagnosi-Loader-Ristretto-20261209/diagnostica.py"
DIRECT = O / "BKL046-R18-R2-Diagnosi-LoadLibrary-20261209/diagnostica.py"
MINIMAL = O / "BKL046-R18-R2-Diagnosi-Eseguibile-Minimo-v2-20261209/diagnostica.py"
GRAPH = O / "BKL046-R18-R2-Diagnosi-Dipendenze-Windows-20261209/riscontro.json"
AUTHORITY = "a3f32292c4e8dab24392f65178eaead3a2f1956be1633ce25e20188446063c0c"


class Mapping(c.Structure):
    _fields_ = [(name, w.DWORD) for name in ("read", "write", "execute", "all")]


class SecurityAttributes(c.Structure):
    _fields_ = [("length", w.DWORD), ("descriptor", c.c_void_p), ("inherit", w.BOOL)]


STATION_MASKS = {"READ_CONTROL":0x20000, "READATTRIBUTES":2, "GLOBALATOMS":32, "ENUMERATE":256}
DESKTOP_MASKS = {"READ_CONTROL":0x20000, "READOBJECTS":1, "CREATEWINDOW":2, "WRITEOBJECTS":128}


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def execute(path, raw):
    scope = dict(__file__=str(path), __name__="isolated_desktop_probe")
    exec(compile(raw, str(path), "exec"), scope)
    return scope


def load_baseline(pin):
    source, ending = pinned(LOADER, pin).decode().rsplit("\nmain(Path(sys.argv[1]))", 1)
    marker = "0x08000004,None,str(work)"
    if ending.strip() or source.count(marker) != 1:
        raise ValueError("Frozen launch boundary differs")
    return execute(LOADER, source.replace(marker, "0x0000000C,None,str(work)"))


def main(output):
    plan = json.loads(pinned(ROOT / "protocollo.json", AUTHORITY))
    pins, targets = plan["pins"], plan["targets"]
    prior = json.loads(pinned(GRAPH, pins["graph"]))
    previous = {(row["name"], row["profile"]): row["exit"] for row in prior["records"]}
    scope = load_baseline(pins["loader"])
    pe = execute(MINIMAL, pinned(MINIMAL, pins["minimal"]))
    direct = execute(DIRECT, pinned(DIRECT, pins["direct"]))
    api, bind = scope["api"], scope["bind"]
    must = api["must"]
    user = c.WinDLL("user32", use_last_error=True)
    adv, kernel = api["A"], api["K"]
    get_station = bind(user, "GetProcessWindowStation", w.HANDLE)
    get_desktop = bind(user, "GetThreadDesktop", w.HANDLE, w.DWORD)
    tid = bind(kernel, "GetCurrentThreadId", w.DWORD)()
    get_info = bind(user, "GetUserObjectInformationW", w.BOOL, w.HANDLE, c.c_int, c.c_void_p, w.DWORD, c.POINTER(w.DWORD))
    open_station = bind(user, "OpenWindowStationW", w.HANDLE, w.LPCWSTR, w.BOOL, w.DWORD)
    close_station = bind(user, "CloseWindowStation", w.BOOL, w.HANDLE)
    open_desktop = bind(user, "OpenDesktopW", w.HANDLE, w.LPCWSTR, w.DWORD, w.BOOL, w.DWORD)
    close_desktop = bind(user, "CloseDesktop", w.BOOL, w.HANDLE)
    set_desktop = bind(user, "SetThreadDesktop", w.BOOL, w.HANDLE)
    create_desktop = bind(user, "CreateDesktopW", w.HANDLE, w.LPCWSTR, w.LPCWSTR, c.c_void_p,
                          w.DWORD, w.DWORD, c.POINTER(SecurityAttributes))
    convert = bind(adv, "ConvertStringSecurityDescriptorToSecurityDescriptorW", w.BOOL, w.LPCWSTR,
                   w.DWORD, c.POINTER(c.c_void_p), c.POINTER(w.DWORD))
    duplicate = bind(adv, "DuplicateToken", w.BOOL, w.HANDLE, c.c_int, c.POINTER(w.HANDLE))
    get_security = bind(user, "GetUserObjectSecurity", w.BOOL, w.HANDLE, c.POINTER(w.DWORD),
                        c.c_void_p, w.DWORD, c.POINTER(w.DWORD))
    access = bind(adv, "AccessCheck", w.BOOL, c.c_void_p, w.HANDLE, w.DWORD, c.POINTER(Mapping),
                  c.c_void_p, c.POINTER(w.DWORD), c.POINTER(w.DWORD), c.POINTER(w.BOOL))

    def obj_info(handle, kind, value):
        n = w.DWORD()
        must(get_info(handle, kind, c.byref(value), c.sizeof(value), c.byref(n)))
        return value

    def obj_name(handle):
        return obj_info(handle, 2, c.create_unicode_buffer(256)).value

    def descriptor(handle):
        security = w.DWORD(7)
        n = w.DWORD()
        if get_security(handle, c.byref(security), None, 0, c.byref(n)):
            raise ValueError("Unexpected zero-length security descriptor")
        if c.get_last_error() != 122 or not 1 <= n.value <= 65536:
            raise c.WinError(c.get_last_error())
        buf = c.create_string_buffer(n.value)
        must(get_security(handle, c.byref(security), buf, c.sizeof(buf), c.byref(n)))
        return buf

    def mapped_rights(sd, token, mapping, rights):
        result = {}
        for label, mask in rights.items():
            privileges = c.create_string_buffer(4096)
            size = w.DWORD(c.sizeof(privileges))
            granted = w.DWORD()
            allowed = w.BOOL()
            must(access(sd, token, mask, c.byref(mapping), privileges, c.byref(size),
                        c.byref(granted), c.byref(allowed)))
            result[label] = bool(allowed.value)
        return result

    class UserObjectFlags(c.Structure):
        _fields_ = [("inherit", w.BOOL), ("reserved", w.BOOL), ("flags", w.DWORD)]

    role, spare = ("S-1-5-21-18533652-32417123-44882915-" + str(10000+secrets.randbelow(1000000000))
                   for _ in range(2))
    if role == spare:
        raise ValueError("Fixture SID collision")
    owner = api["owner_sid"]()
    old_station, old_desktop = get_station(), get_desktop(tid)
    station_name, old_name = obj_name(old_station), obj_name(old_desktop)
    visible = bool(obj_info(old_station, 1, UserObjectFlags()).flags & 1)
    read_station = 0x20303 if visible else 0x20103
    write_station = 0x2001c if visible else 0x2000c
    all_station = 0xF037F if visible else 0xF016F
    station_map = Mapping(read_station, write_station, 0x20060, all_station)
    desktop_map = Mapping(0x20041, 0x200be, 0x20100, 0xf01ff)
    station = open_station(station_name, False, 0x20000)
    if not station:
        raise c.WinError(c.get_last_error())
    desktops = []
    records, checks = [], {}
    old = None
    try:
        old = open_desktop(old_name, 0, False, 0x20000)
        if not old:
            raise c.WinError(c.get_last_error())
        station_sd, old_sd = descriptor(station), descriptor(old)
        contexts = {"default": (None, old_sd)}
        for label, grant in (("ownerOnly", ""), ("restrictedRoleGranted", f"(A;;0xF01FF;;;{role})")):
            name = "DSGFixture" + secrets.token_hex(16)
            existing = open_desktop(name, 0, False, 0x20000)
            if existing:
                must(close_desktop(existing))
                raise ValueError("One-time desktop already exists")
            if c.get_last_error() != 2:
                raise c.WinError(c.get_last_error())
            security = c.c_void_p()
            must(convert(f"D:P(A;;0xF01FF;;;{owner}){grant}", 1, c.byref(security), None))
            try:
                attrs = SecurityAttributes(c.sizeof(SecurityAttributes), security, False)
                handle = create_desktop(name, None, None, 0, 0x201FF, c.byref(attrs))
                if not handle:
                    raise c.WinError(c.get_last_error())
                desktops.append((name, handle))
            finally:
                api["free"](security)
            if obj_name(handle) != name or name == old_name:
                raise ValueError("Temporary desktop identity differs")
            if obj_name(get_desktop(tid)) != old_name:
                must(set_desktop(old_desktop))
            contexts[label] = (station_name + "\\" + name, descriptor(handle))

        template = pe["witness"]("kernel32.dll", "ExitProcess")
        parent = Path(tempfile.gettempdir()).resolve(strict=True)
        with pe["scratch_directory"](parent) as work:
            api["protect"](work, owner, role, spare, (0x1200A9, 0x1200A9))
            witnesses = {}
            for index, name in enumerate(targets):
                exe = work / f"load-{index}.exe"
                raw = direct["witness"](template, name, 0x800)
                with exe.open("xb") as writer:
                    writer.write(raw)
                api["protect"](exe, owner, role, spare, (0x1200A9, 0x1200A9))
                witnesses[name] = (exe, raw)
            for profile, sids in (("control", set()), ("restricted", {role, "S-1-1-0", "S-1-5-32-545"})):
                with scope["restricted"](sids) as token:
                    impersonation = w.HANDLE()
                    must(duplicate(token, 2, c.byref(impersonation)))
                    try:
                        station_access = mapped_rights(station_sd, impersonation, station_map, STATION_MASKS)
                        desktop_access = {k: mapped_rights(sd, impersonation, desktop_map, DESKTOP_MASKS)
                                          for k, (_, sd) in contexts.items()}
                        checks[profile] = dict(station=station_access, desktops=desktop_access)
                    finally:
                        must(api["close"](impersonation))
                    for key, (startup, _sd) in contexts.items():
                        for name, (exe, _raw) in witnesses.items():
                            status = scope["process_case"](token, sids, exe, [], work, startup)
                            code = status.get("exitCode")
                            if not status.get("restrictedListVerified") or code is None:
                                raise ValueError(f"No verified exit: {profile}/{key}/{name}")
                            if key == "default" and code != previous[(name, profile)]:
                                raise ValueError(f"Frozen loader baseline differs: {profile}/{name}")
                            if profile == "control" and code != 37:
                                raise ValueError(f"Control did not load DLL: {key}/{name}")
                            records.append(dict(profile=profile, desktop=key, target=name, exitCode=code))
            for exe, raw in witnesses.values():
                if exe.read_bytes() != raw:
                    raise ValueError("Test image changed")
        if bytes(descriptor(station)) != bytes(station_sd) or bytes(descriptor(old)) != bytes(old_sd):
            raise ValueError("Existing object descriptor changed")
        tested = checks["restricted"]["desktops"]
        if any(tested["ownerOnly"].values()) or not all(tested["restrictedRoleGranted"].values()):
            raise ValueError("Temporary desktop permissions did not separate the profiles")
    finally:
        try:
            if obj_name(get_desktop(tid)) != old_name:
                must(set_desktop(old_desktop))
            for name, handle in reversed(desktops):
                must(close_desktop(handle))
                opened = open_desktop(name, 0, False, 0x20000)
                if opened:
                    must(close_desktop(opened))
                    raise ValueError("Temporary desktop still exists after cleanup")
                if c.get_last_error() != 2:
                    raise c.WinError(c.get_last_error())
        finally:
            if old:
                must(close_desktop(old))
            must(close_station(station))
    if obj_name(get_station()) != station_name or obj_name(get_desktop(tid)) != old_name:
        raise ValueError("Original caller context was not restored")
    result = dict(schema=plan["schema"], protocolSha256=AUTHORITY, access=checks, records=records,
                  existingDescriptorsUnchanged=True, fixtureDesktopsRetired=len(desktops),
                  nativeExecutions=0, productionQualified=False, signatures=0)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(result, writer, sort_keys=True, indent=2)
        writer.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
