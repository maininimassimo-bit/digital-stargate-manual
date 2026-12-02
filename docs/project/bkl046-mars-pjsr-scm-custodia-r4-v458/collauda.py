from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile


HERE = Path(__file__).parent


def scan(lib):
    state = lib["STATE"]
    assert lib["path_identity"](state, True) == lib["STATE_ID"]
    assert lib["path_identity"](state / "host.lock", False) == lib["LOCK_ID"]
    for name, pin in lib["PINS"].items():
        assert sha256((state / name).read_bytes()).hexdigest() == pin
    assert not (state / (lib["RESERVATION"]+"-released.json")).exists()


def rejects(call, reason):
    try:
        call()
    except ValueError as exc:
        assert str(exc) == reason, (str(exc), reason)
    else:
        raise AssertionError(reason)


def enter_reject(scope, reason):
    def invoke():
        with scope:
            raise AssertionError("Unexpected entry")
    rejects(invoke, reason)


def child(lib_path, folder, executable):
    probe = """
from pathlib import Path
import sys
p=Path(sys.argv[1]); scope={"__file__":str(p)}; exec(compile(p.read_bytes(),str(p),"exec"),scope)
root=Path(sys.argv[2]); output=[]
for name, access, sharing in (("host.lock", 0xC0000000, 0), ("active.json", 0x40000000, 7)):
    try:
        with scope["hold"](root/name, False, access, sharing):
            output.append(0)
    except OSError as exc:
        output.append(exc.winerror)
print(*output)
"""
    done = subprocess.run([executable, "-I", "-B", "-S", "-c", probe, str(lib_path), str(folder)],
                          capture_output=True, check=True, text=True, timeout=15)
    return tuple(map(int, done.stdout.split()))


def main(destination):
    module = HERE / "custodia_r4.py"
    source = module.read_bytes()
    lib = {"__file__": str(module)}
    exec(compile(source, str(module), "exec"), lib)
    scan(lib)
    scope, identity = (lib[key] for key in ("retained_scope", "path_identity"))
    reservation = lib["RESERVATION"]
    active = "active.json"
    acquired = reservation+"-acquired.json"
    original = reservation+"-original.json"
    release = reservation+"-released.json"
    enter_reject(lib["production_scope"](), "R4_CUSTODY_PRODUCTION_SCOPE")
    with tempfile.TemporaryDirectory(prefix="r4-fixture-", dir=HERE) as name:
        state = Path(name)
        for file in ("host.lock", active, acquired, original):
            (state / file).write_bytes(b"fixture-retained" if file != original else b"fixture-original")
        pins = {k: sha256((state / k).read_bytes()).hexdigest() for k in (active, acquired, original)}
        args = (state, identity(state, True), identity(state / "host.lock", False), pins, reservation)
        with scope(*args) as verify:
            assert verify() == pins[active]
            denied = child(module, state, sys.executable)
            assert denied == (32, 32)
            (state / release).write_bytes(b"fixture")
            rejects(verify, "R4_CUSTODY_RELEASE_PRESENT")
            (state / release).unlink()
        rejects(verify, "R4_CUSTODY_SCOPE_CLOSED")
        assert child(module, state, sys.executable) == (0, 0)
        with scope(*args) as verify_again:
            assert verify_again() == pins[active]
        (state / original).write_bytes(b"fixture-corrupted")
        enter_reject(scope(*args), "R4_CUSTODY_RECORD_PIN")
        moved = state / "previous.lock"
        (state / "host.lock").rename(moved)
        (state / "host.lock").write_bytes(b"replacement")
        enter_reject(scope(*args), "R4_CUSTODY_LOCK_PIN")
    scan(lib)
    output = {"schema": "BKL046_MARS_R4_CUSTODY_FIXTURE_V1",
              "moduleSha256": sha256(source).hexdigest(),
              "separateProcessSharingViolations": list(denied), "releasedHandleReopened": True,
              "closedVerifierRejected": True, "lateReleaseRejected": True, "changedRecordRejected": True,
              "replacementLockRejected": True, "outsideProductionPathRejected": True,
              "canonicalInspectedReadOnly": True, "canonicalLockAcquired": False,
              "scmChanged": False, "nativeStarted": False}
    with Path(destination).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(output, out, sort_keys=True, indent=2)
        out.write("\n")


if __name__ == "__main__":
    main(sys.argv[1])

