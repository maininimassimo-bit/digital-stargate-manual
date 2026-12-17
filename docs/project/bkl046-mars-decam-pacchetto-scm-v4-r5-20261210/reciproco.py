"""Give the signed interactive operator query and wait access to this SCM process."""

from contextlib import ExitStack
import ctypes as ct
from hashlib import sha256
import os
from pathlib import Path
import re


ACCESS_PIN = "655cbd06c9a03f0e740d04a1456c95d0e523e4a27e6129ac943eab2ae435e37b"
SID = re.compile(r"S-1-5-21-(?:[0-9]+-){3}[0-9]+")


def _grant(api, sid, expected_session, verify):
    need = api["need"]
    need(type(sid) is str and SID.fullmatch(sid), "DECAM_SCM_OBSERVER_SID")
    handle = api["open_process"](api["QUERY_AND_WAIT"] | api["READ_CONTROL"] | api["WRITE_DAC"], False, os.getpid())
    if not handle:
        raise ct.WinError(ct.get_last_error())
    with ExitStack() as stack:
        stack.callback(api["close_handle"], handle)
        own = api["facts"](handle)
        need(own["pid"] == os.getpid() and own["session"] == expected_session, "DECAM_SCM_SELF_SESSION")
        pointer = api["P"]()
        if not api["parse_sid"](sid, ct.byref(pointer)):
            raise ct.WinError(ct.get_last_error())
        stack.callback(api["free"], pointer)
        sid_bytes = ct.string_at(pointer, api["sid_length"](pointer))
        acl, before = api["read_acl"](handle, stack)
        exact = (0, 0, api["QUERY_AND_WAIT"], sid_bytes)
        existing = [row for row in before if row[3] == sid_bytes]
        need(not existing or existing == [exact], "DECAM_SCM_OBSERVER_EXISTING_ACE")
        verify()
        if existing:
            return False
        entry = api["Entry"](exact[2], 1, 0, api["Trustee"](None, 0, 0, 0, pointer.value))
        merged = api["P"]()
        result = api["set_entries"](1, ct.byref(entry), acl, ct.byref(merged))
        if merged:
            stack.callback(api["free"], merged)
        api["error_code"](result)
        planned = api["aces"](merged)
        need(planned.count(exact) == 1 and [row for row in planned if row != exact] == before,
             "DECAM_SCM_OBSERVER_ACL_SCOPE")
        verify()
        _, current = api["read_acl"](handle, stack)
        need(current == before and api["facts"](handle) == own, "DECAM_SCM_OBSERVER_ACL_DRIFT")
        api["error_code"](api["set_info"](handle, api["PROCESS_OBJECT"], api["DACL_INFORMATION"],
                                        None, None, merged, None))
        _, observed = api["read_acl"](handle, stack)
        need(observed == planned and api["facts"](handle) == own, "DECAM_SCM_OBSERVER_ACL_READBACK")
        verify()
        return True


def grant_observer(root, token, image_path_sha256, sid, read_lease):
    # The dispatcher calls this only after verifying the signed request and matching its handoff hash.
    path = Path(root) / "accesso.py"
    source = path.read_bytes()
    if sha256(source).hexdigest() != ACCESS_PIN:
        raise ValueError("DECAM_SCM_OBSERVER_ACCESS_PIN")
    api = {"__name__": "pinned_win32_acl", "__file__": str(path)}
    exec(compile(source, str(path), "exec"), api)
    with token["retain_operator"](image_path_sha256) as verify_service:
        baseline = read_lease()

        def verify():
            verify_service()
            if read_lease() != baseline:
                raise ValueError("DECAM_SCM_OBSERVER_LEASE_DRIFT")

        return _grant(api, sid, 0, verify)
