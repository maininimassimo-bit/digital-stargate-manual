"""Observe the native image search context and loaded executable modules on DSG-Shared."""
from contextlib import contextmanager
import ctypes as ct
from ctypes import wintypes as w
from hashlib import file_digest
from pathlib import Path
import stat

WINDOWS = Path("C:/Windows")
APP = Path("C:/Program Files/PixInsight/bin")
IMAGE = APP / "PixInsight.exe"
QT_CORE = APP / "Qt6Core.dll"
QT_PLATFORM = APP / "qt-plugins/platforms/qwindows.dll"
QT_CONFIG = APP / "qt.conf"
PROFILE = Path("C:/Users/DSGSetup")
SYSTEM_ROOTS = (WINDOWS / "System32", WINDOWS / "WinSxS")
STATIC_PINS = {
    QT_CONFIG: "4bc2d416f332aef31cbd925107d6fc18a4818bb8d5ae45dff9ec5f5e0995b388",
    QT_PLATFORM: "e5d93a2a250b2090bd23420b8273612a2051afffb45ab190517f12a4663bb417",
}
MAX_MODULES = 2048

kernel = ct.WinDLL("kernel32", use_last_error=True)
open_process = kernel.OpenProcess
open_process.argtypes = [w.DWORD, w.BOOL, w.DWORD]
open_process.restype = w.HANDLE
process_times = kernel.GetProcessTimes
process_times.argtypes = [w.HANDLE] + [ct.POINTER(w.FILETIME)] * 4
process_times.restype = w.BOOL
close_handle = kernel.CloseHandle
close_handle.argtypes = [w.HANDLE]
close_handle.restype = w.BOOL
list_modules = kernel.K32EnumProcessModulesEx
list_modules.argtypes = [w.HANDLE, ct.POINTER(w.HMODULE), w.DWORD, ct.POINTER(w.DWORD), w.DWORD]
list_modules.restype = w.BOOL
module_name = kernel.K32GetModuleFileNameExW
module_name.argtypes = [w.HANDLE, w.HMODULE, w.LPWSTR, w.DWORD]
module_name.restype = w.DWORD


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def path_identity(path, *, directory):
    info = path.lstat()
    kind = stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode)
    require(path.is_absolute() and not str(path).startswith("\\\\") and kind and
            not info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT and
            path.resolve(strict=True) == path, "PJSR_IMAGE_MODULE_PATH")
    return info.st_dev, info.st_ino, info.st_birthtime_ns


def check_pins(read_hold):
    """Use the parent's existing same-handle hash and custody primitive."""
    with read_hold(QT_CONFIG, STATIC_PINS[QT_CONFIG]), read_hold(QT_PLATFORM, STATIC_PINS[QT_PLATFORM]):
        path_identity(APP, directory=True)
        path_identity(PROFILE, directory=True)
        path_identity(PROFILE / "AppData/Local/Temp", directory=True)


def child_context():
    """Construct an explicit native launch context without inheriting plugin or search overrides."""
    local = PROFILE / "AppData/Local"
    return dict(cwd=str(APP), env={
        "SystemRoot": str(WINDOWS),
        "WINDIR": str(WINDOWS),
        "PATH": str(APP) + ";" + str(SYSTEM_ROOTS[0]),
        "USERPROFILE": str(PROFILE),
        "LOCALAPPDATA": str(local),
        "APPDATA": str(PROFILE / "AppData/Roaming"),
        "ProgramData": r"C:\ProgramData",
        "TEMP": str(local / "Temp"),
        "TMP": str(local / "Temp"),
    })


@contextmanager
def observe_handle(process, before):
    require(process.observe() == before and process.pid == before["pid"], "PJSR_IMAGE_PROCESS_IDENTITY")
    handle = open_process(0x0400 | 0x0010, False, process.pid)
    if not handle:
        raise ct.WinError(ct.get_last_error())
    try:
        times = [w.FILETIME() for _ in range(4)]
        if not process_times(handle, *(ct.byref(item) for item in times)):
            raise ct.WinError(ct.get_last_error())
        ticks = str((times[0].dwHighDateTime << 32) | times[0].dwLowDateTime)
        require(ticks == before["creationFiletime"], "PJSR_IMAGE_PROCESS_IDENTITY")
        yield handle
        require(process.observe() == before, "PJSR_IMAGE_PROCESS_DRIFT")
    finally:
        close_handle(handle)


def snapshot(process, before):
    with observe_handle(process, before) as handle:
        modules = (w.HMODULE * MAX_MODULES)()
        needed = w.DWORD()
        if not list_modules(handle, modules, ct.sizeof(modules), ct.byref(needed), 3):
            raise ct.WinError(ct.get_last_error())
        count, remainder = divmod(needed.value, ct.sizeof(w.HMODULE))
        require(not remainder and 0 < count <= MAX_MODULES, "PJSR_IMAGE_MODULE_COUNT")
        paths = []
        for image_handle in modules[:count]:
            filename = ct.create_unicode_buffer(32768)
            length = module_name(handle, image_handle, filename, len(filename))
            if length == 0:
                raise ct.WinError(ct.get_last_error())
            require(length < len(filename) - 1, "PJSR_IMAGE_MODULE_NAME")
            path = Path(filename.value)
            path_identity(path, directory=False)
            paths.append(path)
    require(len(set(paths)) == len(paths), "PJSR_IMAGE_MODULE_DUPLICATE")
    return tuple(sorted(paths))


def validate_paths(paths, *, roots, required):
    observed = set(paths)
    require(required.keys() <= observed, "PJSR_IMAGE_REQUIRED_MODULE")
    require(all(any(module.is_relative_to(root) for root in roots) for module in observed),
            "PJSR_IMAGE_MODULE_OUTSIDE_ROOT")
    for module, pin in required.items():
        before = path_identity(module,directory=False)
        with module.open("rb") as stream:
            require(file_digest(stream,"sha256").hexdigest() == pin, "PJSR_IMAGE_LOADED_MODULE_PIN")
        require(path_identity(module,directory=False) == before, "PJSR_IMAGE_MODULE_DRIFT")
    return len(observed)


def verify_loaded(process, facts, *, image_pin, qt_core_pin):
    first = snapshot(process, facts)
    checked = validate_paths(first, roots=(APP, *SYSTEM_ROOTS),
        required={IMAGE: image_pin, QT_CORE: qt_core_pin, QT_PLATFORM: STATIC_PINS[QT_PLATFORM]})
    require(snapshot(process, facts) == first, "PJSR_IMAGE_MODULE_DRIFT")
    return checked