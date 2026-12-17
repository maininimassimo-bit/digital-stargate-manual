"""Observe volume free-space and I/O of an already identified Windows process."""
import argparse
import ctypes as c
from ctypes import wintypes as w
import json
from pathlib import Path
import shutil
import time

KERNEL = c.WinDLL("kernel32", use_last_error=True)
QUERY_AND_WAIT = 0x00101000
WAIT_OBJECT = 0
WAIT_TIMEOUT = 258


class FileTime(c.Structure):
    _fields_ = [("low", w.DWORD), ("high", w.DWORD)]

    @property
    def ticks(self):
        return (self.high << 32) | self.low


class IoCounters(c.Structure):
    _fields_ = [(name, c.c_uint64) for name in (
        "readOperations", "writeOperations", "otherOperations",
        "readBytes", "writeBytes", "otherBytes",
    )]


def api(name, restype, *args):
    function = getattr(KERNEL, name)
    function.restype, function.argtypes = restype, args
    return function


open_process = api("OpenProcess", w.HANDLE, w.DWORD, w.BOOL, w.DWORD)
close_handle = api("CloseHandle", w.BOOL, w.HANDLE)
wait_process = api("WaitForSingleObject", w.DWORD, w.HANDLE, w.DWORD)
process_times = api("GetProcessTimes", w.BOOL, w.HANDLE, *([c.POINTER(FileTime)] * 4))
process_io = api("GetProcessIoCounters", w.BOOL, w.HANDLE, c.POINTER(IoCounters))
process_image = api("QueryFullProcessImageNameW", w.BOOL, w.HANDLE, w.DWORD, w.LPWSTR, c.POINTER(w.DWORD))


def check(ok):
    if not ok:
        raise c.WinError(c.get_last_error())


def identity(handle):
    times = (FileTime(), FileTime(), FileTime(), FileTime())
    check(process_times(handle, *(c.byref(item) for item in times)))
    filename = c.create_unicode_buffer(32768)
    length = w.DWORD(len(filename))
    check(process_image(handle, 0, filename, c.byref(length)))
    return times[0].ticks, Path(filename.value)


def running(handle):
    status = wait_process(handle, 0)
    if status not in (WAIT_OBJECT, WAIT_TIMEOUT):
        raise c.WinError(c.get_last_error())
    return status == WAIT_TIMEOUT


def counter(handle):
    data = IoCounters()
    check(process_io(handle, c.byref(data)))
    return data.writeBytes


def monitor(pid, expected_create, image, roots, interval, timeout, *, notify=lambda: None):
    if not (0 < pid < 2**32 and 0 < expected_create and 0.05 <= interval <= 5 and 0 < timeout <= 3600):
        raise ValueError("observer parameters")
    roots = tuple(Path(root) for root in roots)
    if not roots or any(not root.is_absolute() or root != Path(root.anchor) for root in roots):
        raise ValueError("volume roots required")
    handle = open_process(QUERY_AND_WAIT, False, pid)
    check(handle)
    try:
        if identity(handle) != (expected_create, Path(image)) or not running(handle):
            raise ValueError("original live process identity differs")
        initial = {str(root): shutil.disk_usage(root).free for root in roots}
        minimum = dict(initial)
        initial_write = peak_write = counter(handle)
        notify()
        start = time.monotonic()
        samples = 1
        exited = False
        while True:
            for root in roots:
                key = str(root)
                minimum[key] = min(minimum[key], shutil.disk_usage(root).free)
            peak_write = max(peak_write, counter(handle))
            samples += 1
            if not running(handle):
                exited = True
                break
            remaining = timeout - (time.monotonic() - start)
            if remaining <= 0:
                break
            time.sleep(min(interval, remaining))
        return {
            "pid": pid, "creationFileTime": expected_create, "image": Path(image).name,
            "samples": samples, "originalProcessExited": exited,
            "initialFreeBytes": initial, "minimumObservedFreeBytes": minimum,
            "processWriteBytesObservedDelta": peak_write - initial_write,
            "attributedVolumeWrites": False, "nativeAdmissionRequested": False,
        }
    finally:
        close_handle(handle)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pid", type=int, required=True)
    parser.add_argument("--creation", type=int, required=True)
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--volume", type=Path, action="append", required=True)
    parser.add_argument("--interval", type=float, default=0.1)
    parser.add_argument("--timeout", type=float, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    result = monitor(args.pid, args.creation, args.image, args.volume, args.interval, args.timeout)
    with args.output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, sort_keys=True, indent=2)
        file.write("\n")


if __name__ == "__main__":
    main()
