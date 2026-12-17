"""Prepare and hold a no-data PJSR entry. The caller owns R4 and process launch."""
from contextlib import contextmanager, ExitStack
import ctypes as ct
from ctypes import wintypes as w
from hashlib import file_digest, sha256
import msvcrt
import os
from pathlib import Path
import stat

HERE = Path(__file__).parent
DEP = HERE.parent / "BKL046-MARS-PJSR-terminale-integrato-v376/genera-terminale.py"
IMAGE = Path("C:/Program Files/PixInsight/bin/PixInsight.exe")
R4 = Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1")
FLAGS = ("-n", "--automation-mode", "--no-startup-scripts", "--no-startup-check-updates")
RUNTIME_PINS = {
    IMAGE.with_name("qt.conf"): "4bc2d416f332aef31cbd925107d6fc18a4818bb8d5ae45dff9ec5f5e0995b388",
    IMAGE.parent / "qt-plugins/platforms/qwindows.dll": "e5d93a2a250b2090bd23420b8273612a2051afffb45ab190517f12a4663bb417",
    IMAGE: "76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943",
    IMAGE.with_name("Qt6Core.dll"): "003edeb73338f8640ce18f36f45641e48e018509ed8eea47159d8f8f1a2f9c1e",
    R4 / "CURRENT.json": "da446f4272522fd192f6de3dab61fb63b22a0f4f8491772ae4475ca0cb2518dd",
    R4 / "MANIFEST-R4.json": "61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150",
    R4 / "coordinator.py": "d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335",
}

kernel = ct.WinDLL("kernel32", use_last_error=True)
kernel.CreateFileW.argtypes = [w.LPCWSTR,w.DWORD,w.DWORD,ct.c_void_p,w.DWORD,w.DWORD,w.HANDLE]
kernel.CreateFileW.restype = w.HANDLE
kernel.CloseHandle.argtypes = [w.HANDLE]
kernel.CloseHandle.restype = w.BOOL
INVALID_HANDLE = ct.c_void_p(-1).value


def require(condition, message):
    if not condition:
        raise ValueError(message)


def directory_identity(path):
    item = path.lstat()
    require(stat.S_ISDIR(item.st_mode) and not item.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT,
            "WITNESS_NATIVE_DIRECTORY_TYPE")
    return item.st_dev, item.st_ino, item.st_birthtime_ns


def file_identity(item):
    require(stat.S_ISREG(item.st_mode) and item.st_nlink == 1 and
            not item.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT, "WITNESS_NATIVE_FILE_TYPE")
    return item.st_dev, item.st_ino, item.st_birthtime_ns, item.st_size, item.st_mtime_ns


@contextmanager
def directory_hold(path):
    # No delete-sharing keeps the checked directory name stable during the handoff.
    handle = kernel.CreateFileW(str(path), 0x80, 3, None, 3, 0x02200000, None)
    if handle == INVALID_HANDLE:
        raise ct.WinError(ct.get_last_error())
    try:
        yield
    finally:
        kernel.CloseHandle(handle)


@contextmanager
def file_hold(path, pin):
    before = file_identity(path.lstat())
    # Share reads only: no write, delete or replacement while the bytes are in custody.
    handle = kernel.CreateFileW(str(path), 0x80000000, 1, None, 3, 0x00200000, None)
    if handle == INVALID_HANDLE:
        raise ct.WinError(ct.get_last_error())
    try:
        fd = msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
    except BaseException:
        kernel.CloseHandle(handle)
        raise
    with os.fdopen(fd, "rb") as stream:
        require(file_identity(os.fstat(stream.fileno())) == before and file_identity(path.lstat()) == before,
                "WITNESS_NATIVE_OPEN_DRIFT")
        require(file_digest(stream,"sha256").hexdigest() == pin and file_identity(path.lstat()) == before,
                "WITNESS_NATIVE_PIN:" + path.name)
        yield


def renderer():
    raw = DEP.read_bytes()
    require(sha256(raw).hexdigest() == "b076a52fefb01d4706c2b2b877470f9384e06b92ab3f3646b8534543fe53240a",
            "WITNESS_NATIVE_RENDERER_PIN")
    namespace = {"__file__": str(DEP), "__name__": "pjsr_renderer"}
    exec(compile(raw,str(DEP),"exec"),namespace)
    return namespace["render"]


@contextmanager
def prepare(scope, grant, *, verified_admission):
    scope, grant = dict(scope), dict(grant)
    rendered = renderer()(scope,grant,verified_admission=verified_admission)
    require(os.environ.get("COMPUTERNAME","").upper()=="DSG-SHARED", "WITNESS_NATIVE_HOST")
    entry_root = HERE.parent / "BKL046-MARS-PJSR-ingresso-nativo-v354" / "runs" / scope["reservation"]
    source = entry_root / "witness.js"

    def check_live():
        require(verified_admission(dict(scope),dict(grant)) is True, "WITNESS_NATIVE_LEASE_LOST")

    with ExitStack() as held:
        parent_ids = {}
        for folder in reversed(entry_root.parents):
            parent_ids[folder] = directory_identity(folder)
            held.enter_context(directory_hold(folder))
            require(directory_identity(folder)==parent_ids[folder],"WITNESS_NATIVE_DIRECTORY_DRIFT")
        for path, pin in RUNTIME_PINS.items():
            held.enter_context(file_hold(path,pin))
        check_live()
        entry_root.mkdir()
        parent_ids[entry_root] = directory_identity(entry_root)
        held.enter_context(directory_hold(entry_root))
        with source.open("xb") as file:
            file.write(rendered["script"])
            file.flush()
            os.fsync(file.fileno())
        held.enter_context(file_hold(source,rendered["scriptSha256"]))
        dispatched = False
        active = True

        def take_command():
            nonlocal active, dispatched
            require(active, "WITNESS_NATIVE_CUSTODY_ENDED")
            require(not dispatched, "WITNESS_NATIVE_COMMAND_ALREADY_TAKEN")
            try:
                check_live()
            except Exception:
                active = False
                raise
            require(all(directory_identity(folder)==old for folder,old in parent_ids.items()),
                    "WITNESS_NATIVE_DIRECTORY_DRIFT")
            dispatched = True
            return (str(IMAGE),*FLAGS,"-r="+str(source)), str(entry_root)

        try:
            yield take_command, {key: value for key,value in rendered.items() if key != "script"}
        finally:
            active = False
