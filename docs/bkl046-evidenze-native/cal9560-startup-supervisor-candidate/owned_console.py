"""Read a bounded startup console transcript from the original owned GUI window."""

from hashlib import file_digest
import ctypes as ct
from ctypes import wintypes as wt
import json
from pathlib import Path
import subprocess

from owned_window import WindowCallback, bind, check, get_owner, is_visible, require, ui


POWERSHELL = Path(r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe")
HELPER = Path(__file__).with_name("read-window-text.ps1")
MODULE_PINS = {
    "ImageIntegration-pxm.dll": "8dab04a799b0d269ab00af9ad57617cb80c6f195b668c259dc63350b45d46433",
    "XISF-pxm.dll": "3462ea543d139fab8650cec1e854fe20a0b07f42feb67a37d8e335c5b04b7eba",
}
PI_BIN = Path(r"C:\Program Files\PixInsight\bin")
psapi = ct.WinDLL("psapi", use_last_error=True)
MODULE = wt.HMODULE
enum_modules = bind(psapi, "EnumProcessModulesEx", [
    wt.HANDLE, ct.POINTER(MODULE), wt.DWORD, ct.POINTER(wt.DWORD), wt.DWORD
], wt.BOOL)
module_filename = bind(psapi, "GetModuleFileNameExW", [
    wt.HANDLE, MODULE, wt.LPWSTR, wt.DWORD
], wt.DWORD)


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def module_paths(child):
    first = child.observe()
    require(first["state"] == "RUNNING", "MODULES_ORIGINAL_NOT_RUNNING")
    slots = (MODULE * 1024)()
    needed = wt.DWORD()
    check(enum_modules(child._handle, slots, ct.sizeof(slots), ct.byref(needed), 3))
    width = ct.sizeof(MODULE)
    require(0 < needed.value <= ct.sizeof(slots) and needed.value % width == 0, "MODULE_LIST_BUDGET")
    paths = []
    name = ct.create_unicode_buffer(32768)
    for module in slots[:needed.value // width]:
        amount = module_filename(child._handle, module, name, len(name))
        require(0 < amount < len(name) - 1, "MODULE_PATH_UNRESOLVED")
        paths.append(Path(name.value))
    require(child.observe() == first, "MODULES_ORIGINAL_CHANGED")
    return tuple(paths)


def match_loaded(paths, directory, pins):
    result = {}
    for name, pin in pins.items():
        expected = directory / name
        actual = [path for path in paths if path.name.casefold() == name.casefold()]
        require(actual == [expected] and digest(expected) == pin, "LOADED_MODULE_PIN:" + name)
        result[name] = {"path": str(expected), "sha256": pin}
    return result


def verify_loaded_modules(child):
    initial = module_paths(child)
    result = match_loaded(initial, PI_BIN, MODULE_PINS)
    require(initial == module_paths(child), "MODULE_SET_CHANGED")
    return result


def read_owned_text(child, title):
    def identify():
        return child.window(lambda value: value == title)

    before = identify()
    from base64 import b64encode
    from hashlib import sha256

    raw = HELPER.read_bytes()
    require(sha256(raw).hexdigest() == "814182c60bcb0c84b7325ce4ffb8abf8ebcdccc7e78fcaa2969b7660c277318a", "CONSOLE_HELPER_HASH")
    hwnd, pid = int(before["hwnd"]), int(before["pid"])
    command = "& {\n" + raw.decode("utf-8") + f"\n}} -WindowHandle {hwnd} -ProcessId {pid}"
    encoded = b64encode(command.encode("utf-16-le")).decode("ascii")
    output = subprocess.run([str(POWERSHELL), "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded],
                            capture_output=True, check=False, timeout=10,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    require(output.returncode == 0, output.stderr.decode("utf-8", errors="replace")[-4000:])
    require(0 < len(output.stdout) <= 524288, "CONSOLE_RESULT_BUDGET")
    observed = json.loads(output.stdout)
    require(observed["windowHandle"] == before["hwnd"] and observed["pid"] == before["pid"] and
            identify() == before, "CONSOLE_ORIGINAL_WINDOW_CHANGED")
    fallback = native_edit_text(before) if not observed["candidates"] else []
    require(identify() == before, "CONSOLE_ORIGINAL_WINDOW_CHANGED")
    return before, observed["candidates"] or fallback


def select_console(candidates, host_sha256):
    """Require the complete tokens in one observed provider value."""
    marker = "STARTUP_REVIEW_HOST_SHA256=" + host_sha256
    matching = [text for text in candidates
                if text.startswith("Initializing PixInsight...")
                and "V8 JavaScript runtime initialized." in text
                and "66 of 66 module(s) installed." in text
                and text.splitlines().count(marker) == 1]
    require(len(matching) == 1, "CONSOLE_EXACT_TRANSCRIPT_REQUIRED")
    raw = matching[0].encode("utf-8")
    require(0 < len(raw) <= 65536, "CONSOLE_TRANSCRIPT_BUDGET")
    import re
    require(not re.search("PCL Win32 System Exception|Access violation|C0000005", matching[0], re.I),
            "CONSOLE_STARTUP_MEMORY_FAULT")
    return raw

def native_edit_text(window):
    """Read standard Win32 Edit controls under the same HWND when UIA has no text."""
    enum_children = bind(ui, "EnumChildWindows", [wt.HWND, WindowCallback, wt.LPARAM], wt.BOOL)
    class_name = bind(ui, "GetClassNameW", [wt.HWND, wt.LPWSTR, ct.c_int], ct.c_int)
    style = bind(ui, "GetWindowLongW", [wt.HWND, ct.c_int], wt.LONG)
    send = bind(ui, "SendMessageTimeoutW", [
        wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM, wt.UINT, wt.UINT, ct.POINTER(ct.c_size_t)
    ], wt.LPARAM)
    found = []
    inspected = []

    @WindowCallback
    def candidate(hwnd, _):
        inspected.append(hwnd)
        if len(inspected) > 256:
            return False
        pid = wt.DWORD()
        label = ct.create_unicode_buffer(256)
        if (get_owner(hwnd, ct.byref(pid)) and pid.value == window["pid"] and is_visible(hwnd)
                and not style(hwnd, -16) & 0x20 and class_name(hwnd, label, len(label))
                and (label.value == "Edit" or label.value.startswith("WindowsForms10.EDIT."))):
            found.append(hwnd)
        return True

    enum_children(int(window["hwnd"]), candidate, 0)
    require(len(inspected) <= 256, "CONSOLE_NATIVE_TREE_BUDGET")
    texts = []
    for hwnd in found:
        length = ct.c_size_t()
        check(send(hwnd, 14, 0, 0, 2, 500, ct.byref(length)))
        require(length.value <= 65536, "CONSOLE_NATIVE_TEXT_BUDGET")
        if length.value == 0:
            continue
        buffer = ct.create_unicode_buffer(length.value + 1)
        count = ct.c_size_t()
        check(send(hwnd, 13, len(buffer), ct.addressof(buffer), 2, 500, ct.byref(count)))
        pid = wt.DWORD()
        require(get_owner(hwnd, ct.byref(pid)) and pid.value == window["pid"]
                and count.value == length.value, "CONSOLE_NATIVE_TEXT_CHANGED")
        texts.append(buffer.value)
    return texts
