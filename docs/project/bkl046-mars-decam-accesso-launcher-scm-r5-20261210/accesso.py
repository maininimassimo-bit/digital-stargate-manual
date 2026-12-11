"""Grant the fixed DECam operator and deployment roles query and wait rights."""

from contextlib import ExitStack
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import struct
import sys


OPERATOR_SID = "S-1-5-80-726993227-3746257700-2751424190-944329698-1838485362"
DEPLOYMENT_SID = "S-1-5-80-1971840987-1227746385-4222169090-3446975832-2680377561"
ROLE_SIDS = (OPERATOR_SID, DEPLOYMENT_SID)
QUERY_AND_WAIT = 0x101000
READ_CONTROL = 0x20000
WRITE_DAC = 0x40000
PROCESS_OBJECT = 6
DACL_INFORMATION = 4
COORDINATOR = Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/coordinator.py")
COORDINATOR_SHA = "d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335"
P = ct.c_void_p
kernel = ct.WinDLL("kernel32", use_last_error=True)
security = ct.WinDLL("advapi32", use_last_error=True)


class Trustee(ct.Structure):
    _fields_ = [("multiple", P), ("operation", w.DWORD), ("form", w.DWORD), ("kind", w.DWORD), ("name", P)]


class Entry(ct.Structure):
    _fields_ = [("mask", w.DWORD), ("mode", w.DWORD), ("inherit", w.DWORD), ("trustee", Trustee)]


def api(dll, name, args, restype):
    function = getattr(dll, name)
    function.argtypes, function.restype = args, restype
    return function


open_process = api(kernel, "OpenProcess", [w.DWORD, w.BOOL, w.DWORD], w.HANDLE)
close_handle = api(kernel, "CloseHandle", [w.HANDLE], w.BOOL)
free = api(kernel, "LocalFree", [P], P)
process_id = api(kernel, "GetProcessId", [w.HANDLE], w.DWORD)
process_times = api(kernel, "GetProcessTimes", [w.HANDLE] + [ct.POINTER(w.FILETIME)] * 4, w.BOOL)
process_session = api(kernel, "ProcessIdToSessionId", [w.DWORD, ct.POINTER(w.DWORD)], w.BOOL)
wait = api(kernel, "WaitForSingleObject", [w.HANDLE, w.DWORD], w.DWORD)
parse_sid = api(security, "ConvertStringSidToSidW", [w.LPCWSTR, ct.POINTER(P)], w.BOOL)
sid_length = api(security, "GetLengthSid", [P], w.DWORD)
get_info = api(security, "GetSecurityInfo", [w.HANDLE, w.DWORD, w.DWORD, P, P, ct.POINTER(P), P, ct.POINTER(P)], w.DWORD)
set_info = api(security, "SetSecurityInfo", [w.HANDLE, w.DWORD, w.DWORD, P, P, P, P], w.DWORD)
set_entries = api(security, "SetEntriesInAclW", [w.ULONG, ct.POINTER(Entry), P, ct.POINTER(P)], w.DWORD)
get_ace = api(security, "GetAce", [P, w.DWORD, ct.POINTER(P)], w.BOOL)


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def error_code(code):
    if code:
        raise ct.WinError(code)


def facts(handle):
    pid = process_id(handle)
    times = (w.FILETIME * 4)()
    session = w.DWORD()
    if not pid or not process_times(handle, *(ct.byref(row) for row in times)) or not process_session(pid, ct.byref(session)):
        raise ct.WinError(ct.get_last_error())
    need(wait(handle, 0) == 258, "DECAM_PROCESS_ACL_EXITED")
    return {"pid": pid, "creationFiletime": str(times[0].dwHighDateTime << 32 | times[0].dwLowDateTime),
            "session": session.value}


def process_tree():
    raw = COORDINATOR.read_bytes()
    need(sha256(raw).hexdigest() == COORDINATOR_SHA, "DECAM_PROCESS_ACL_TOOLHELP_PIN")
    namespace = {"__name__": "pinned_toolhelp", "__file__": str(COORDINATOR)}
    exec(compile(raw, str(COORDINATOR), "exec"), namespace)
    return namespace["toolhelp"]()


def aces(acl):
    header = ct.string_at(acl, 8)
    revision, _, size, count, _ = struct.unpack("<BBHHH", header)
    need(revision in (2, 4) and size >= 8 and count <= 1024, "DECAM_PROCESS_ACL_HEADER")
    result = []
    for index in range(count):
        pointer = P()
        if not get_ace(acl, index, ct.byref(pointer)):
            raise ct.WinError(ct.get_last_error())
        kind, flags, length = struct.unpack("<BBH", ct.string_at(pointer, 4))
        need(kind in (0, 1) and 16 <= length <= size, "DECAM_PROCESS_ACL_ACE_TYPE")
        raw = ct.string_at(pointer, length)
        mask, = struct.unpack_from("<I", raw, 4)
        result.append((kind, flags, mask, raw[8:]))
    return result


def read_acl(handle, stack):
    acl, descriptor = P(), P()
    code = get_info(handle, PROCESS_OBJECT, DACL_INFORMATION, None, None, ct.byref(acl), None, ct.byref(descriptor))
    if descriptor:
        stack.callback(free, descriptor)
    error_code(code)
    need(bool(acl), "DECAM_PROCESS_ACL_MISSING")
    return acl, aces(acl)


def grant_query_and_wait(expected, *, owner=None):
    """Only alter the owner or a direct child in the owner's session."""
    need(set(expected) == {"pid", "creationFiletime", "session"} and
         type(expected["pid"]) is int and 0 < expected["pid"] <= 0xffffffff and
         type(expected["session"]) is int and expected["session"] > 0 and
         type(expected["creationFiletime"]) is str and re.fullmatch("[1-9][0-9]{0,19}", expected["creationFiletime"]),
         "DECAM_PROCESS_ACL_EXPECTATION")
    own = os.getpid() if owner is None else owner
    topology = process_tree()
    need(owner is None or topology.get(os.getpid(), (None, None))[1] == own,
         "DECAM_PROCESS_ACL_HELPER_OWNER")
    own_session = w.DWORD()
    need(process_session(own, ct.byref(own_session)) and own_session.value == expected["session"] and
         (expected["pid"] == own or topology.get(expected["pid"], (None, None))[1] == own),
         "DECAM_PROCESS_ACL_RELATION")
    with ExitStack() as stack:
        handle = open_process(QUERY_AND_WAIT | READ_CONTROL | WRITE_DAC, False, expected["pid"])
        if not handle:
            raise ct.WinError(ct.get_last_error())
        stack.callback(close_handle, handle)
        need(facts(handle) == expected, "DECAM_PROCESS_ACL_IDENTITY")
        current_acl, before = read_acl(handle, stack)
        entries, additions = [], []
        for role_sid in ROLE_SIDS:
            sid = P()
            if not parse_sid(role_sid, ct.byref(sid)):
                raise ct.WinError(ct.get_last_error())
            stack.callback(free, sid)
            binary = ct.string_at(sid, sid_length(sid))
            exact = (0, 0, QUERY_AND_WAIT, binary)
            existing = [row for row in before if row[3] == binary]
            if existing:
                need(existing == [exact], "DECAM_PROCESS_ACL_EXISTING_SCOPE")
            else:
                entries.append(Entry(QUERY_AND_WAIT, 1, 0, Trustee(None, 0, 0, 0, sid.value)))
                additions.append(exact)
        if not entries:
            return False
        access = (Entry * len(entries))(*entries)
        new_acl = P()
        code = set_entries(len(access), access, current_acl, ct.byref(new_acl))
        if new_acl:
            stack.callback(free, new_acl)
        error_code(code)
        planned = aces(new_acl)
        need(all(planned.count(row) == 1 for row in additions)
             and [row for row in planned if row not in additions] == before
             and facts(handle) == expected, "DECAM_PROCESS_ACL_DIFF")
        _, immediately_before = read_acl(handle, stack)
        need(immediately_before == before, "DECAM_PROCESS_ACL_DRIFT")
        error_code(set_info(handle, PROCESS_OBJECT, DACL_INFORMATION, None, None, new_acl, None))
        _, actual = read_acl(handle, stack)
        need(actual == planned and facts(handle) == expected, "DECAM_PROCESS_ACL_READBACK")
        return True


def launcher_tree(request):
    need(type(request) is dict and set(request) == {"callerPid", "guardianPid", "parentPid", "parentFiletime"}
         and all(type(request[key]) is int and 0 < request[key] <= 0xffffffff
                 for key in ("callerPid", "guardianPid", "parentPid")), "DECAM_PROCESS_ACL_LAUNCHER_FIELDS")
    owner, guardian, parent = (request[key] for key in ("callerPid", "guardianPid", "parentPid"))
    need(len({owner, guardian, parent, os.getpid()}) == 4 and os.getppid() == owner,
         "DECAM_PROCESS_ACL_HELPER_OWNER")
    tree = process_tree()
    need(all(tree.get(pid, (None, None))[1] == owner for pid in (os.getpid(), guardian, parent)),
         "DECAM_PROCESS_ACL_LAUNCHER_TREE")
    with ExitStack() as stack:
        held = {}
        for pid in (owner, guardian, parent):
            handle = open_process(QUERY_AND_WAIT, False, pid)
            if not handle:
                raise ct.WinError(ct.get_last_error())
            held[pid] = handle
            stack.callback(close_handle, handle)
        observation = {pid: facts(handle) for pid, handle in held.items()}
        need(observation[parent]["creationFiletime"] == request["parentFiletime"]
             and len({row["session"] for row in observation.values()}) == 1
             and int(observation[owner]["creationFiletime"]) <= int(observation[guardian]["creationFiletime"])
             <= int(observation[parent]["creationFiletime"]),
             "DECAM_PROCESS_ACL_LAUNCHER_IDENTITY")
        for pid in (owner, guardian, parent):
            grant_query_and_wait(observation[pid], owner=owner)
        need({pid: facts(handle) for pid, handle in held.items()} == observation,
             "DECAM_PROCESS_ACL_LAUNCHER_DRIFT")
    return {"caller": observation[owner], "guardian": observation[guardian], "originalParent": observation[parent],
            "accessMask": QUERY_AND_WAIT, "observerServiceSids": list(ROLE_SIDS)}


if __name__ == "__main__":
    raw = sys.stdin.buffer.read(4097)
    need(0 < len(raw) <= 4096, "DECAM_PROCESS_ACL_INPUT")
    print(json.dumps(launcher_tree(json.loads(raw)), sort_keys=True))
