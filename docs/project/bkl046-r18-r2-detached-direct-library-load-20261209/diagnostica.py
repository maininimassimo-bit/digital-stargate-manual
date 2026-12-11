"""Separate Windows DLL initialization from the Python module entrypoint."""
from hashlib import sha256
import json
from pathlib import Path
import secrets
from struct import pack, pack_into
import sys
import tempfile


ROOT = Path(__file__).parent
PRIOR = Path("O:/BKL046-R18-R2-Diagnosi-Loader-Ristretto-20261209/diagnostica.py")
TEMPLATE = Path("O:/BKL046-R18-R2-Diagnosi-Eseguibile-Minimo-v2-20261209/diagnostica.py")
MANIFEST = Path("O:/BKL046-R18-R2-Custodia-Runtime-Privato-20261209/runtime.json")
IMPORTS = Path("O:/BKL046-R18-R2-Diagnosi-Import-Nativi-20261209/riscontro.json")
INSTALLED = Path(r"C:\Program Files\DSG-MARS-v12-Signer\python")
SYSTEM = ("ws2_32.dll", "user32.dll", "ole32.dll", "oleaut32.dll", "crypt32.dll", "bcrypt.dll")
ABSENT = "dsg-bkl046-fixture-intentionally-absent-75ed10e8.dll"
PRIVATE = (
    "DLLs/libffi-8.dll", "DLLs/libcrypto-3-x64.dll", "DLLs/libssl-3-x64.dll",
    "DLLs/_socket.pyd", "DLLs/_decimal.pyd", "DLLs/_ctypes.pyd", "DLLs/_hashlib.pyd", "DLLs/_ssl.pyd",
)
DEPENDENCIES = ("python312.dll", "python3.dll", "vcruntime140.dll", "vcruntime140_1.dll")
FUNCTIONS = (b"LoadLibraryExW", b"GetLastError", b"ExitProcess")
LOADED = 37
ERROR_BASE = 0x10000


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def witness_code(target_rva, flags):
    code = bytearray(b"\x48\x83\xec\x28")  # Reserve x64 ABI home space; align RSP for calls.

    def rip(opcode, target):
        code.extend(opcode)
        code.extend(pack("<i", target - (0x1000 + len(code) + 4)))

    rip(b"\x48\x8d\x0d", target_rva)  # lea rcx, [filename]
    code.extend(b"\x31\xd2\x41\xb8" + pack("<I", flags))  # xor edx, edx; mov r8d, flags
    rip(b"\xff\x15", 0x2060)  # call [LoadLibraryExW]
    code.extend(b"\x48\x85\xc0\x75\x00")  # test rax, rax; jnz success
    success_jump = len(code) - 1
    rip(b"\xff\x15", 0x2068)  # call [GetLastError]
    code.extend(b"\x8d\x88" + pack("<I", ERROR_BASE) + b"\xeb\x00")  # lea ecx, [rax + base]; jmp exit
    exit_jump = len(code) - 1
    code[success_jump] = len(code) - success_jump - 1
    code.extend(b"\xb9" + pack("<I", LOADED))  # mov ecx, 37
    code[exit_jump] = len(code) - exit_jump - 1
    rip(b"\xff\x15", 0x2070)  # call [ExitProcess]
    code.extend(b"\xcc")  # Stop this fixture if ExitProcess unexpectedly returns.
    return code


def witness(template, name, flags):
    image = bytearray(template)
    ff = b"".join(pack("<H", 0) + entry + b"\0" for entry in FUNCTIONS)
    offsets = (0x20A0, 0x20A0 + len(FUNCTIONS[0]) + 3,
               0x20A0 + len(FUNCTIONS[0]) + len(FUNCTIONS[1]) + 6)
    target = name.encode("utf-16-le") + b"\0\0"
    code = witness_code(0x20E0, flags)
    pack_into("<I", image, 0x190, len(code))
    pack_into("<I", image, 0x1B8, 0xE0 + len(target))
    pack_into("<II", image, 0x98 + 112 + 12 * 8, 0x2060, 32)
    image[512:1024] = code.ljust(512, b"\0")
    image[1024:1536] = bytes(512)
    pack_into("<IIIII", image, 1024, 0x2028, 0, 0, 0x2080, 0x2060)
    pack_into("<4Q", image, 1024 + 0x28, *offsets, 0)
    pack_into("<4Q", image, 1024 + 0x60, *offsets, 0)
    image[1024 + 0x80:1024 + 0x8D] = b"kernel32.dll\0"
    image[1024 + 0xA0:1024 + 0xA0 + len(ff)] = ff
    image[1024 + 0xE0:1024 + 0xE0 + len(target)] = target
    return bytes(image)


def main(output):
    plan = json.loads(pinned(ROOT / "protocollo.json", "7f7a22ad78613ae919d04c7f6296962f7266673df1447455a9d5e3877dcd1291"))
    import_report = json.loads(pinned(IMPORTS, plan["importReport"]))
    failures = [r["module"] for r in import_report["cases"] if r["profile"] == "restricted" and r["plain"]["exitCode"] != LOADED]
    if failures != ["_hashlib", "ssl", "_ctypes", "ctypes"]:
        raise ValueError("Frozen preceding failure differs")
    files = json.loads(pinned(MANIFEST, plan["runtimeManifest"]))["files"]
    source, ending = pinned(PRIOR, plan["loader"]).decode().rsplit("\nmain(Path(sys.argv[1]))", 1)
    marker = "0x08000004,None,str(work)"
    if ending.strip() or source.count(marker) != 1:
        raise ValueError("Frozen launch boundary differs")
    scope = dict(__file__=str(PRIOR), __name__="direct_load_fixture")
    exec(compile(source.replace(marker, "0x0000000C,None,str(work)"), str(PRIOR), "exec"), scope)
    pe = dict(__file__=str(TEMPLATE), __name__="fixed_pe_template")
    exec(compile(pinned(TEMPLATE, plan["peTemplate"]), str(TEMPLATE), "exec"), pe)

    api = scope["api"]
    owner = api["owner_sid"]()
    role, spare = ("S-1-5-21-18533652-32417123-44882915-" + str(10000 + secrets.randbelow(1000000000))
                   for _ in range(2))
    if role == spare:
        raise ValueError("Fixture SID collision")
    template = pe["witness"]("kernel32.dll", "ExitProcess")
    parent = Path(tempfile.gettempdir()).resolve(strict=True)
    records, hashes, local = [], {}, {}
    with pe["scratch_directory"](parent) as work:
        api["protect"](work, owner, role, spare, (0x1200A9, 0x1200A9))
        for name in (*PRIVATE, *DEPENDENCIES):
            target = work / Path(name).name
            payload = pinned(INSTALLED / name, files[name]["sha256"])
            with target.open("xb") as writer:
                writer.write(payload)
            api["protect"](target, owner, role, spare, (0x1200A9, 0x1200A9))
            local[target] = files[name]["sha256"]
        specs = [(name, 0x800) for name in (*SYSTEM, ABSENT)]
        specs.extend((Path(name).name, 0xA00) for name in PRIVATE)
        for index, (name, flags) in enumerate(specs):
            executable = work / f"load-{index}.exe"
            raw = witness(template, name, flags)
            with executable.open("xb") as writer:
                writer.write(raw)
            api["protect"](executable, owner, role, spare, (0x1200A9, 0x1200A9))
            digest = sha256(raw).hexdigest()
            hashes[name] = digest
            local[executable] = digest
            for profile, sids in (("control", set()), ("restricted", {role, "S-1-1-0", "S-1-5-32-545"})):
                with scope["restricted"](sids) as token:
                    status = scope["process_case"](token, sids, executable, [], work, None)
                code = status.get("exitCode")
                if not status.get("restrictedListVerified") or code is None:
                    raise RuntimeError(f"No verified exit: {name}/{profile}")
                error = code - ERROR_BASE if ERROR_BASE <= code <= ERROR_BASE + 0xFFFF else None
                if name == ABSENT and error != 126:
                    raise ValueError("Missing-DLL control did not report Win32 126")
                if profile == "control" and name != ABSENT and code != LOADED:
                    raise ValueError(f"Positive control failed: {name} {status}")
                if name != ABSENT and code != LOADED and error is None:
                    raise ValueError(f"Unexpected witness status: {name}/{profile} {status}")
                records.append(dict(name=name, profile=profile, flags=flags, exit=code, loaded=code == LOADED, winError=error))
        for path, digest in local.items():
            pinned(path, digest)
    result = dict(schema=plan["schema"], protocolSha256=sha256((ROOT / "protocollo.json").read_bytes()).hexdigest(),
                  records=records, witnessSha256=hashes, productionQualified=False, nativeExecutions=0, signatures=0)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(result, writer, sort_keys=True, indent=2)
        writer.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
