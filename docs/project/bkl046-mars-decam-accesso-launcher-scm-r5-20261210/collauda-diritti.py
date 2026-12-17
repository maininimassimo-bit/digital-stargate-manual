"""Check both roles against Windows access checks on an owned child."""
from contextlib import ExitStack
import ctypes as ct
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def load(source, expected):
    raw = source.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError("DECAM_ACL_TEST_DEPENDENCY")
    module = {"__name__": "pinned_access_test", "__file__": str(source)}
    exec(compile(raw, str(source), "exec"), module)
    return module


def main():
    old = load(ROOT.parent / "BKL046-MARS-DECam-Accesso-Processi-SCM-V4-20261210/collauda.py",
               "7a6cbbb61c64f1ce6adad9921fa8294d950c825f13320008e7a8e811b58ab97f")
    api = load(ROOT / "accesso.py", "1857717a15d0a244da74a655a4570c454ffa83b13124962da63480b4e89fa71f")
    exercise, check, refuse = (old[key] for key in ("access", "checked", "refuse"))
    query = api["QUERY_AND_WAIT"]
    command = [sys.executable, "-I", "-S", "-B", "-c", "import sys; sys.stdin.buffer.read(1)"]
    with subprocess.Popen(command, stdin=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW) as child:
        try:
            with ExitStack() as stack:
                handle = api["open_process"](query | api["READ_CONTROL"], False, child.pid)
                check(handle)
                stack.callback(api["close_handle"], handle)
                original = api["read_acl"](handle, stack)[1]
                identity = api["facts"](handle)
                checks = []
                for principal in (*api["ROLE_SIDS"], "S-1-5-80-1971840987-1227746385-4222169090-3446975832-2680377562"):
                    sid = ct.c_void_p()
                    check(api["parse_sid"](principal, ct.byref(sid)))
                    stack.callback(api["free"], sid)
                    sid_bytes = ct.string_at(sid, api["sid_length"](sid))
                    token = old["restrictive_token"](stack, sid)
                    assert not exercise(handle, token, query)
                    checks.append((principal, sid_bytes, token))

                grant = api["grant_query_and_wait"]
                refuse(lambda: grant({**identity, "creationFiletime": "1"}), "DECAM_PROCESS_ACL_IDENTITY")
                assert api["read_acl"](handle, stack)[1] == original
                assert grant(identity) is True
                assert grant(identity) is False
                actual = api["read_acl"](handle, stack)[1]
                exact = [(0, 0, query, binary) for _, binary, _ in checks[:2]]
                assert all(actual.count(ace) == 1 for ace in exact)
                assert [ace for ace in actual if ace not in exact] == original
                for _, _, token in checks[:2]:
                    assert exercise(handle, token, query)
                    for denied in (1, 2, 0x20, api["WRITE_DAC"], query | 1):
                        assert not exercise(handle, token, denied)
                assert not exercise(handle, checks[2][2], query)

                child.stdin.close()
                assert child.wait(timeout=5) == 0
                refuse(lambda: api["facts"](handle), "DECAM_PROCESS_ACL_EXITED")
        finally:
            if child.poll() is None:
                child.kill()
                child.wait(timeout=5)
    print(json.dumps(dict(actualChildProcess=True, realAccessCheck=True, bothRestrictedRoles=True,
                          thirdRoleDenied=True, existingAcesUnchanged=True, idempotent=True,
                          wrongCreationTimeRefused=True, exitedProcessRefused=True,
                          productionServiceTokenUsed=False, admissionRequested=False, pixInsightStarted=False),
                     indent=2))


if __name__ == "__main__":
    main()