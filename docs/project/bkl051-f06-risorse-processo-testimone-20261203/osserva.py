import argparse
from contextlib import contextmanager
import ctypes as ct
from ctypes import wintypes as wt
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time


class Performance(ct.Structure):
    _fields_ = [("cb", wt.DWORD)] + [(name, ct.c_size_t) for name in (
        "commit", "limit", "peak", "ram", "available", "cache", "kernel",
        "kernel_paged", "kernel_nonpaged", "page")] + [
            ("handles", wt.DWORD), ("processes", wt.DWORD), ("threads", wt.DWORD)]


class ProcessMemory(ct.Structure):
    _fields_ = [("cb", wt.DWORD), ("faults", wt.DWORD)] + [
        (name, ct.c_size_t) for name in ("peak_ws", "ws", "peak_paged", "paged",
                                       "peak_nonpaged", "nonpaged", "pagefile", "peak_pagefile", "private")]


kernel = ct.WinDLL("kernel32", use_last_error=True)
psapi = ct.WinDLL("psapi", use_last_error=True)


def bind(library, name, returns, *args):
    func = getattr(library, name)
    func.restype, func.argtypes = returns, args
    return func


open_process = bind(kernel, "OpenProcess", wt.HANDLE, wt.DWORD, wt.BOOL, wt.DWORD)
close_handle = bind(kernel, "CloseHandle", wt.BOOL, wt.HANDLE)
wait_handle = bind(kernel, "WaitForSingleObject", wt.DWORD, wt.HANDLE, wt.DWORD)
exit_code = bind(kernel, "GetExitCodeProcess", wt.BOOL, wt.HANDLE, ct.POINTER(wt.DWORD))
times = bind(kernel, "GetProcessTimes", wt.BOOL, wt.HANDLE, *([ct.POINTER(wt.FILETIME)] * 4))
system_memory = bind(psapi, "GetPerformanceInfo", wt.BOOL, ct.POINTER(Performance), wt.DWORD)
process_memory = bind(psapi, "GetProcessMemoryInfo", wt.BOOL, wt.HANDLE, ct.POINTER(ProcessMemory), wt.DWORD)
WAIT_SIGNALED, WAIT_TIMEOUT = 0, 0x102
QUERY_LIMITED_AND_SYNCHRONIZE = 0x00101000


def check(status):
    if not status:
        raise ct.WinError(ct.get_last_error())


def timestamp(handle):
    values = [wt.FILETIME() for _ in range(4)]
    check(times(handle, *[ct.byref(value) for value in values]))
    return (values[0].dwHighDateTime << 32) | values[0].dwLowDateTime


@contextmanager
def process_handle(pid):
    handle = open_process(QUERY_LIMITED_AND_SYNCHRONIZE, False, pid)
    check(handle)
    try:
        yield handle
    finally:
        check(close_handle(handle))


def wait(handle, millis):
    state = wait_handle(handle, millis)
    if state not in (WAIT_TIMEOUT, WAIT_SIGNALED):
        raise ct.WinError(ct.get_last_error())
    return state == WAIT_SIGNALED


def memory():
    perf = Performance()
    perf.cb = ct.sizeof(perf)
    check(system_memory(ct.byref(perf), perf.cb))
    if perf.page <= 0 or perf.limit < perf.commit or perf.ram < perf.available:
        raise ValueError("Inconsistent system counters")
    return dict(physicalTotalBytes=perf.ram * perf.page, physicalAvailableBytes=perf.available * perf.page,
                commitLimitBytes=perf.limit * perf.page, committedBytes=perf.commit * perf.page,
                commitAvailableBytes=(perf.limit - perf.commit) * perf.page)


def sample(handle, roots, started):
    mem = ProcessMemory()
    mem.cb = ct.sizeof(mem)
    process = {"privateCommitBytes": None, "workingSetBytes": None}
    if process_memory(handle, ct.byref(mem), mem.cb):
        process = {"privateCommitBytes": mem.private, "workingSetBytes": mem.ws}
    else:
        error = ct.get_last_error()
        if wait(handle, 0):
            return None
        process["processMemoryWinError"] = error
    return dict(elapsedNs=time.monotonic_ns() - started, system=memory(), process=process,
                freeBytes={root: shutil.disk_usage(root).free for root in roots})


def observe(pid, expected, roots, seconds, period_ms, first_sample=None):
    if not 1 <= seconds <= 7200 or not 50 <= period_ms <= 5000 or not roots:
        raise ValueError("Observation bounds invalid")
    samples = []
    with process_handle(pid) as handle:
        if timestamp(handle) != expected:
            raise ValueError("PROCESS_CREATION_MISMATCH")
        start = time.monotonic_ns()
        deadline = start + seconds * 10**9
        while not wait(handle, 0) and time.monotonic_ns() < deadline:
            value = sample(handle, roots, start)
            if value is not None:
                samples.append(value)
                if first_sample is not None and len(samples) == 1:
                    first_sample()
            remaining_ms = (deadline - time.monotonic_ns()) // 10**6
            if remaining_ms <= 0 or wait(handle, min(remaining_ms, period_ms)):
                break
        exited = wait(handle, 0)
        final = wt.DWORD()
        if exited:
            check(exit_code(handle, ct.byref(final)))
        after = dict(system=memory(), freeBytes={root: shutil.disk_usage(root).free for root in roots})
    return dict(pid=pid, creationFiletime=expected, sameHandleExitObserved=exited,
                termination='PROCESS_EXIT' if exited else 'OBSERVATION_DEADLINE',
                exitCode=final.value if exited else None, samples=samples, final=after)


def witness(path):
    with process_handle(os.getpid()) as handle:
        print(timestamp(handle), flush=True)
    if sys.stdin.readline().strip() != "GO":
        raise ValueError("Missing test witness command")
    memory_block = bytearray(96 * 1024**2)
    for offset in range(0, len(memory_block), 4096):
        memory_block[offset] = 123
    with path.open("xb") as f:
        block = os.urandom(1024**2)
        for _ in range(24):
            f.write(block)
        f.flush()
        os.fsync(f.fileno())
        time.sleep(1.7)
    path.unlink()
    return 37 if memory_block[0] == 123 else 38


def self_test(scratch):
    if scratch.drive.upper() != "O:":
        raise ValueError("Test requires isolated O: scratch")
    with tempfile.TemporaryDirectory(prefix="f06-resource-witness-", dir=scratch) as name:
        fixture = Path(name) / "witness.bin"
        with subprocess.Popen([sys.executable, "-I", "-S", "-B", __file__, "witness", str(fixture)],
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
                              creationflags=subprocess.CREATE_NO_WINDOW) as child:
            try:
                creation = int(child.stdout.readline())
                try:
                    observe(child.pid, creation + 1, [str(scratch)], 1, 200)
                except ValueError as exc:
                    if str(exc) != "PROCESS_CREATION_MISMATCH":
                        raise
                else:
                    raise ValueError("Wrong creation identity accepted")

                def allow_fixture():
                    child.stdin.write("GO\n")
                    child.stdin.flush()

                values = observe(child.pid, creation, ["C:\\", str(scratch)], 10, 200, allow_fixture)
                child.wait(timeout=2)
                if not values["sameHandleExitObserved"] or values["exitCode"] != child.returncode or child.returncode != 37:
                    raise ValueError("Expected witnessed exit not captured")
                data = values["samples"]
                private = [s["process"]["privateCommitBytes"] for s in data]
                if not private or any(value is None for value in private):
                    raise ValueError("Process counters missing")
                disk_samples = [s["freeBytes"][str(scratch)] for s in data]
                delta_private = max(private) - private[0]
                delta_disk = disk_samples[0] - min(disk_samples)
                if delta_private < 80 * 1024**2 or delta_disk < 20 * 1024**2 or fixture.exists():
                    raise ValueError("Expected test load not observed")
            finally:
                if child.poll() is None:
                    child.kill()
                    child.wait(timeout=2)
    return dict(schema="DSG_SHARED_NATIVE_RESOURCE_WITNESS_V1", wrongCreationRejected=True,
                witnessedPrivateCommitIncreaseBytes=delta_private,
                witnessedOutputDecreaseBytes=delta_disk,
                newPixInsightProcessStarted=False, admissionRequested=False, observation=values)


def entry():
    parser = argparse.ArgumentParser()
    modes = parser.add_subparsers(dest="mode", required=True)
    single = modes.add_parser("watch")
    single.add_argument("pid", type=int)
    single.add_argument("creation_filetime", type=int)
    single.add_argument("seconds", type=int)
    single.add_argument("period_ms", type=int)
    single.add_argument("out", type=Path)
    single.add_argument("roots", nargs="+")
    test = modes.add_parser("self-test")
    test.add_argument("scratch", type=Path)
    test.add_argument("out", type=Path)
    child = modes.add_parser("witness")
    child.add_argument("path", type=Path)
    args = parser.parse_args()
    if args.mode == "witness":
        return witness(args.path)
    result = (self_test(args.scratch) if args.mode == "self-test" else
              observe(args.pid, args.creation_filetime, args.roots, args.seconds, args.period_ms))
    with args.out.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, sort_keys=True, indent=2)
        out.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(entry())
