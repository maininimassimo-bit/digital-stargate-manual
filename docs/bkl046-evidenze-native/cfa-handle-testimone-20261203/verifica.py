"""Observe an owned Python witness using the archived Windows Popen handle code."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import types


PREFIX = "h002_"
MODULES = (
    ("fresh_header_owned_operation_failure_candidate_h_v1","e2773a96326a128a190a373af1400755506e8f93e5fff48261b3f62bedb34716"),
    ("fresh_header_original_child_custody_candidate_h_v2","869a3d227b51921ba34d46e0d59588055d0a0228188bd5a6a379ffefe3a7dac6"),
    ("suffix196_exited_process_query_candidate_h_v3","9308a71acf974407f09f886213fe5ba57c74d5d721fff4a9d5e2f071d16c1f6a"),
    ("fresh_native_header_visibility_source_factory_h_v1","ef827e5eb1a7a36241da65d3c76e3e0e1ba136f99346a0b2feee2d9b28ead8c2"),
    ("fresh_header_original_handle_identity_exit_candidate_h_v3","3555409b96d47748a4029a42a9477289a48ff0453d3a189b4da8fa823444de2c"),
)
PYTHON = "c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d"
R4 = "7d03d89cd0c2f3198f562a129cc230cb2a76e3191a8a6cff7fb44630eb057f3f"


def checked(path, expected):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Different source: {path.name}")
    return data


def main():
    directory, adapter, destination = map(Path, sys.argv[1:])
    executable = Path(sys.executable)
    checked(executable, PYTHON)
    loaded = []
    for suffix, pin in MODULES:
        name = PREFIX+suffix
        path = directory/(name+".py")
        module = types.ModuleType(name)
        module.__file__ = str(path)
        sys.modules[name] = module
        exec(compile(checked(path,pin),str(path),"exec"),module.__dict__)
        loaded.append(module)
    custody, identities = loaded[1], loaded[-1]
    # Replace only the explicitly nonnative fixture profile for this VM runtime.
    native_profile = identities.PROFILES["header-native"]
    identities.PROFILES["own-python-fixture"] = (str(executable),PYTHON)
    owner = custody.OriginalChildCustody()
    child = owner.launch(
        [str(executable),"-I","-S","-B","-c","import sys; sys.stdin.buffer.read(1)"],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        witness = identities.OriginalHandleIdentity(owner,profile="own-python-fixture")
        before = witness.observe()
        assert witness.observe() == before and before["state"] == "ORIGINAL_HANDLE_RUNNING"
        child.stdin.write(b"q")
        child.stdin.flush()
        child.wait(timeout=8)
        after = witness.observe()
        assert after["state"] == "ORIGINAL_HANDLE_EXIT_OBSERVED"
        assert after["pid"] == before["pid"]
        assert after["creationFiletime"] == before["creationFiletime"]
        assert after["originalHandleExitCode"] == after["popenExitAfter"] == 0
        assert int(after["originalHandleExitFiletime"]) >= int(before["creationFiletime"])
        assert after["freshPidQueriesAfterPin"] == after["processSignalsSent"] == 0
        assert identities.PROFILES["header-native"] == native_profile

        helpers = {"__name__":"pinned_r4"}
        exec(compile(checked(adapter,R4),str(adapter),"exec"),helpers)
        refused = []
        for facts in (before,after):
            try:
                helpers["handle"](facts,facts["state"])
            except ValueError as error:
                assert str(error) == "UNTRUSTED_NATIVE_HANDLE"
                refused.append(facts["state"])
            else:
                raise ValueError("Non-PixInsight profile was accidentally accepted")
    finally:
        if child.poll() is None:
            child.stdin.close()
            child.wait(timeout=8)
        elif not child.stdin.closed:
            child.stdin.close()
    report = dict(
        schema="BKL046_CFA_ORIGINAL_HANDLE_FIXTURE_V1",
        host=__import__("socket").gethostname(),
        before=before, after=after, rejectedByNativeEvidenceProfile=refused,
        admissionRequested=False,pixInsightStarted=False,
    )
    with destination.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report,out,indent=2)
        out.write("\n")


if __name__=="__main__":
    main()
