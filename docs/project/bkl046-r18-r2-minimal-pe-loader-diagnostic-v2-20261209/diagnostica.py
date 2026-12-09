"""Build and run two inert PE witnesses with one documented process-exit import."""
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import secrets
import shutil
from struct import pack_into, unpack_from
import sys
import tempfile
from time import sleep


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def witness(dll, function):
    if (dll, function) not in {("ntdll.dll", "RtlExitUserProcess"), ("kernel32.dll", "ExitProcess")}:
        raise ValueError("Only fixed exit routines are supported")
    image = bytearray(1536)
    image[0:2] = b"MZ"
    pack_into("<I", image, 0x3c, 0x80)
    image[0x80:0x84] = b"PE\0\0"
    pack_into("<HHIIIHH", image, 0x84, 0x8664, 2, 0, 0, 0, 240, 0x22)
    opt = 0x98
    pack_into("<HBB5I", image, opt, 0x20b, 0, 0, 512, 512, 0, 0x1000, 0x1000)
    pack_into("<QII", image, opt + 24, 0x140000000, 4096, 512)
    pack_into("<HHHHHH", image, opt + 40, 6, 0, 0, 0, 6, 0)
    pack_into("<IIIIHH", image, opt + 52, 0, 0x3000, 0x200, 0, 3, 0x8100)
    pack_into("<QQQQII", image, opt + 72, 0x100000, 0x1000, 0x100000, 0x1000, 0, 16)
    pack_into("<II", image, opt + 112 + 8, 0x2000, 40)
    pack_into("<II", image, opt + 112 + 12 * 8, 0x2040, 16)
    pack_into("<8sIIIIIIHHI", image, 0x188, b".text", 11, 0x1000, 512, 512, 0, 0, 0, 0, 0x60000020)
    pack_into("<8sIIIIIIHHI", image, 0x1B0, b".idata", 0xA0, 0x2000, 512, 1024, 0, 0, 0, 0, 0xC0000040)
    # mov ecx, 37; jmp qword ptr [RIP + displacement to the sole IAT slot].
    image[512:519] = b"\xb9\x25\x00\x00\x00\xff\x25"
    pack_into("<i", image, 519, 0x2040 - 0x100B)
    pack_into("<IIIII", image, 1024, 0x2028, 0, 0, 0x2060, 0x2040)
    pack_into("<QQ", image, 1024 + 0x28, 0x2080, 0)
    pack_into("<QQ", image, 1024 + 0x40, 0x2080, 0)
    name = dll.encode("ascii") + b"\0"
    image[1024 + 0x60:1024 + 0x60 + len(name)] = name
    entry = function.encode("ascii") + b"\0"
    image[1024 + 0x82:1024 + 0x82 + len(entry)] = entry
    return bytes(image)


def inspect_image(raw, dll, function):
    if raw[:2] != b"MZ" or len(raw) != 1536:
        raise ValueError("Witness PE geometry differs")
    nt, = unpack_from("<I", raw, 0x3C)
    if raw[nt:nt+4] != b"PE\0\0" or unpack_from("<HH", raw, nt + 4) != (0x8664, 2):
        raise ValueError("Witness PE architecture differs")
    opt = nt + 24
    active = {i: unpack_from("<II", raw, opt+112+i*8) for i in range(16)}
    if {i: value for i, value in active.items() if any(value)} != {1: (0x2000, 40), 12: (0x2040, 16)}:
        raise ValueError("Unexpected PE data directory")
    if unpack_from("<IIIII", raw, 1024) != (0x2028, 0, 0, 0x2060, 0x2040) \
            or any(unpack_from("<IIIII", raw, 1044)) or unpack_from("<QQ", raw, 1088) != (0x2080, 0):
        raise ValueError("Unexpected import descriptors")
    if raw[1120:].split(b"\0", 1)[0] != dll.encode() or raw[1154:].split(b"\0", 1)[0] != function.encode():
        raise ValueError("Unexpected import target")
    return dict(sha256=sha256(raw).hexdigest(), bytes=len(raw), importLibrary=dll, importEntry=function)


@contextmanager
def scratch_directory(parent):
    work = Path(tempfile.mkdtemp(prefix="bkl046-minimal-image-", dir=parent)).resolve(strict=True)
    if work.parent != parent or not work.name.startswith("bkl046-minimal-image-"):
        raise ValueError("Temporary output root differs")
    try:
        yield work
    finally:
        for attempt in range(11):
            if work.resolve(strict=True) != work:
                raise ValueError("Temporary output root moved")
            try:
                shutil.rmtree(work)
                break
            except OSError as error:
                if getattr(error, "winerror", None) not in {5, 32} or attempt == 10:
                    raise
                sleep(.1)


def main(output):
    root = Path(__file__).parent
    authority = "3764058e9d893d7f9824e92716faf7897f029bba14dfd61e1889f549f706b734"
    plan = json.loads(pinned(root / "protocollo.json", authority))
    loader = Path("O:/BKL046-R18-R2-Diagnosi-Loader-Ristretto-20261209/diagnostica.py")
    debug_folder = Path("O:/BKL046-R18-R2-Traccia-Eventi-Loader-20261209")
    source, ending = pinned(loader, plan["loaderSource"]).decode().rsplit("\nmain(Path(sys.argv[1]))", 1)
    if ending.strip():
        raise ValueError("Unexpected loader entrypoint")
    scope = dict(__file__=str(loader), __name__="minimal_launch_probe")
    exec(compile(source, str(loader), "exec"), scope)
    debug = debug_folder / "diagnostica.py"
    previous = json.loads(pinned(debug_folder / "confronto.json", plan["debugReceipt"]))
    if not previous["eventSequenceStableForRestricted"]:
        raise ValueError("Missing prior loader baseline")
    trace = dict(__file__=str(debug), __name__="inert_debug_fixture")
    debug_source = pinned(debug, plan["debugEngine"]).decode()
    terminal = "            if process_exited:\n                return dict(created=True, exitCode=code, events=events)"
    if debug_source.count(terminal) != 1:
        raise ValueError("Frozen debugger completion boundary differs")
    debug_source = debug_source.replace(
        terminal, "            if process_exited:\n                if signaled(process.process, 5000) != 0:"
        "\n                    raise RuntimeError('Fixture exit was not signaled')"
        "\n                return dict(created=True, exitCode=code, events=events)")
    exec(compile(debug_source, str(debug), "exec"), trace)
    api = scope["api"]
    owner = api["owner_sid"]()
    role, spare = ("S-1-5-21-18533652-32417123-44882915-" + str(10000 + secrets.randbelow(1000000000))
                   for _ in range(2))
    if role == spare:
        raise ValueError("Fixture SID collision")
    parent = Path(tempfile.gettempdir()).resolve(strict=True)
    records, fixtures = [], {}
    with scratch_directory(parent) as work:
        api["protect"](work, owner, role, spare, (0x1200A9, 0x1200A9))
        for spec in plan["fixtures"]:
            name, library, entry = (spec[key] for key in ("name", "library", "entry"))
            raw = witness(library, entry)
            if raw != witness(library, entry):
                raise ValueError("Non-deterministic witness generation")
            fixtures[name] = inspect_image(raw, library, entry)
            path = work / name
            with path.open("xb") as file:
                file.write(raw)
            api["protect"](path, owner, role, spare, (0x1200A9, 0x1200A9))
            for profile, sids in (("control", set()), ("restricted", {role, "S-1-1-0", "S-1-5-32-545"})):
                with scope["restricted"](sids) as token:
                    plain = scope["process_case"](token, sids, path, [], work, None)
                    observed = trace["debug_case"](scope, token, sids, path, [], work, work)
                if profile == "control" and (plain.get("exitCode") != 37 or observed.get("exitCode") != 37):
                    raise ValueError(f"Invalid PE fixture positive control: {name}")
                records.append(dict(image=name, profile=profile, plain=plain, debug=observed))
            if path.read_bytes() != raw:
                raise ValueError("Witness bytes changed")
    result = dict(schema=plan["schema"], protocolSha256=authority, fixtures=fixtures, records=records,
                  productionQualified=False, nativeExecutions=0, signatures=0)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(result, writer, sort_keys=True, indent=2, allow_nan=False)
        writer.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
