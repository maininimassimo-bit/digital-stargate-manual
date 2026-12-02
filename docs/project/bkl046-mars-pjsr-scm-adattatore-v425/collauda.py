from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace


HERE = Path(__file__).parent
PIN = "1606bc634d7502e8543e5a81fae3d4bffa5b5fadef9bd540c1bef193d66f16c4"
STATE = Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/active.json")


def rejects(call, reason):
    try:
        call()
    except ValueError as exc:
        assert str(exc) == reason
    else:
        raise AssertionError(f"Expected {reason}")


def main(destination):
    code = HERE/"scm_limitato.py"
    assert sha256(code.read_bytes()).hexdigest() == PIN
    before = STATE.read_bytes()
    assert sha256(before).hexdigest() == "8928901db1f608b24d46a610f5707625073d586c0977b2129ccfc5321fe64a5a"
    lib = runpy.run_path(str(code))
    assert lib["inspect"]() == {"servicePresent": False}
    with lib["handle"]("Schedule", 5) as handle:
        windows = lib["query"](handle)
        assert windows["state"] == 4 and windows["pid"] > 0 and windows["command"]
    dry = lib["prepare_change"]
    candidate = "d"*64
    old = lib["command"](lib["PROBE"])
    new = lib["command"](candidate)
    restricted = {"ServiceSidType": 3, "RequiredPrivileges": ["SeChangeNotifyPrivilege"]}
    original = {"start": 3, "command": old, "account": lib["ACCOUNT"], "serviceType": 16,
                "errorControl": 1, "state": 1, "pid": 0, "winError": 0, "serviceError": 0}
    assert dry(original, restricted, "disable", candidate) == {"start": 4, "command": None}
    disabled = {**original, "start": 4}
    assert dry(disabled, restricted, "point", candidate) == {"start": lib["NO_CHANGE"], "command": new}
    repointed = {**disabled, "command": new}
    assert dry(repointed, restricted, "enable", candidate, qualifies_installed=True) == {"start": 3, "command": None}
    cases = (
        ("wrongAccount", {**original, "account": "LocalSystem"}, restricted, "disable", candidate, "PJSR_SCM_ADAPTER_BOUNDARY"),
        ("wrongCommand", {**original, "command": '"C:\\unexpected.exe"'}, restricted, "disable", candidate, "PJSR_SCM_ADAPTER_BOUNDARY"),
        ("unexpectedPrivilege", original, {**restricted, "RequiredPrivileges": ["SeDebugPrivilege"]},
         "disable", candidate, "PJSR_SCM_ADAPTER_BOUNDARY"),
        ("unrestrictedSid", original, {**restricted, "ServiceSidType": 1}, "disable", candidate, "PJSR_SCM_ADAPTER_BOUNDARY"),
        ("runningService", {**disabled, "state": 4}, restricted, "point", candidate, "PJSR_SCM_ADAPTER_NOT_STOPPED_DISABLED"),
        ("enabledTooEarly", disabled, restricted, "enable", candidate, "PJSR_SCM_ADAPTER_ENABLE_GATE"),
        ("unqualifiedInstall", repointed, restricted, "enable", candidate, "PJSR_SCM_ADAPTER_ENABLE_GATE"),
        ("invalidConfigurationPin", original, restricted, "disable", "not a pin", "PJSR_SCM_ADAPTER_PIN"),
    )
    for _, row, rules, action, pin, reason in cases:
        rejects(lambda: dry(row, rules, action, pin), reason)

    fake = dict(original)
    mutations = []

    @contextmanager
    def open_fixture(name, mask):
        assert name == lib["SERVICE"] and mask == 7
        yield "fixture"

    def change(h, service_type, start, error, command, *untouched):
        assert h == "fixture" and service_type == error == lib["NO_CHANGE"]
        assert untouched == (None, None, None, None, None, None)
        mutations.append((start, command))
        if start != lib["NO_CHANGE"]:
            fake["start"] = start
        if command is not None:
            fake["command"] = command
        return True

    # Isolate all SCM writes in memory.
    apply = lib["apply"]
    apply.__globals__.update({"handle": open_fixture, "query": lambda _: dict(fake),
                              "privileges": lambda: dict(restricted), "api": SimpleNamespace(ChangeServiceConfigW=change)})
    assert apply("disable", candidate) == disabled
    assert apply("point", candidate) == repointed
    assert apply("enable", candidate, qualifies_installed=True) == {**repointed, "start": 3}
    assert len(mutations) == 3 and STATE.read_bytes() == before
    report = {"schema": "BKL046_MARS_PJSR_SCM_ADAPTER_FIXTURE_V1",
              "actualScmQuery": True, "nonexistentMARSServiceConfirmed": True,
              "productionWriteTested": False, "simulatedChanges": ["disabled", "imageRepointed", "demandEnabled"],
              "rejected": [item[0] for item in cases], "serviceStarted": False,
              "canonicalWritten": False, "pixInsightStarted": False}
    with Path(destination).open("x", encoding="utf-8", newline="\n") as file:
        json.dump(report, file, sort_keys=True, indent=2)
        file.write("\n")


if __name__ == "__main__":
    main(sys.argv[1])
