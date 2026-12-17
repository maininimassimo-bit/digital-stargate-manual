import ast
import ctypes as c
from ctypes import wintypes as w
import secrets
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import types

ROOT = Path(__file__).resolve().parent


def module(name, path):
    full_name = "fixture." + name
    raw = path.read_bytes()
    item = types.ModuleType(full_name)
    item.__file__ = str(path)
    sys.modules[full_name] = item
    exec(compile(raw, str(path), "exec"), item.__dict__)
    return item


def instantiate_sources():
    exact = {"probe_session":"5e7425bbfbbecc03179ca00cf09fbffc412d19eef37d47044abd53e2ae797e21",
             "release_custody":"4445af66551a9986cc6cf50af049b63519e9f2fdea2a7054b032e77e553750cd"}
    sources = {}
    for name, pin in exact.items():
        path = ROOT / "fonti" / (name + ".py")
        assert sha256(path.read_bytes()).hexdigest() == pin
        sources[name] = module(name, path)
    sources["probe_entry"] = module("probe_entry", ROOT / "innesto" / "probe_entry.py")
    body = (ROOT / "innesto" / "probe_parent_factory.py").read_text(encoding="utf-8")
    isolated_writer = ast.parse(body[body.index("KERNEL = "):body.index("if __name__")])
    scope = dict(c=c, w=w, Path=Path, secrets=secrets, probe_entry=sources["probe_entry"],
                 WindowsFiles=sources["release_custody"].WindowsFiles)
    exec(compile(isolated_writer, "<tested publisher definitions>", "exec"), scope)
    sources["publisher"] = scope["publish_effects"]
    return sources


def verify_factory():
    text = (ROOT / "innesto" / "probe_parent_factory.py").read_text(encoding="utf-8")
    syntax = ast.parse(text)
    writers = [node for node in ast.walk(syntax) if isinstance(node, ast.keyword)]
    assert sum(node.arg == "entry_builder" and ast.unparse(node.value) == "self.effects_permit.render"
               for node in writers) == 1
    assert sum(node.arg == "verify_after_capture" and ast.unparse(node.value) == "grant_after_original_capture"
               for node in writers) == 1
    assert "self._launch_custody.spawn_original_once(original_spawn, executable, entry, work)" in ast.unparse(syntax)


class Budget:
    def require_running(self):
        return None

    def check(self):
        return None


class Locks:
    def __init__(self, rows, guard, progress_guard):
        self.guard = guard

    def verify(self):
        self.guard()


class Held:
    def __init__(self, process):
        self._process = process

    def identity(self):
        return {"nativeProcessId":self._process.pid}

    def capture(self):
        return self.identity()

    def observe(self):
        return {"identityTrusted":True, "processObservation":"HELD_RUNNING"}


def exercise(modules, root, mode):
    operation = "a" * 32
    work = root / operation
    scope = dict(operationRef=operation, sessionNonce="b"*32, planSha256="c"*64, implementationSha256="d"*64)
    renderer = modules["probe_entry"].render_entry
    effects = modules["probe_entry"].EffectsPermit(renderer, work, scope, modules["publisher"])
    classes = modules["probe_session"]
    target = work / "native-effects-permit.bin"
    budget = Budget()
    child = None
    admissions = 0
    custodian_checks = 0

    class Custody:
        def verify_after_capture(self, process):
            nonlocal custodian_checks
            assert process is child and process.poll() is None
            custodian_checks += 1
            if mode == "custodyLostInStage" and custodian_checks == 2:
                assert len(list(work.glob("*.pending"))) == 1
                raise RuntimeError("CUSTODIAN_EXITED")

    def verify(stage, current):
        nonlocal admissions
        assert current == scope
        if stage == "NATIVE_EFFECTS_PERMIT":
            assert not target.exists()
            admissions += 1
            if mode == "admissionDenied":
                raise ValueError("DENIED_FOR_FIXTURE")

    def prepare(current, actual_budget):
        assert current == scope and actual_budget is budget
        work.mkdir()
        sources = []
        raw = b"/* fixture */"
        for role in modules["probe_entry"].ROLES:
            sources.append(dict(role=role, raw=raw, sha256=sha256(raw).hexdigest()))
        entry = work / "entry.js"
        data = effects.render(sources, current, work.as_posix(),
                              deadline_epoch_milliseconds=1999999999000, maximum_seconds=120)
        entry.write_bytes(data)
        pin = dict(path=entry.as_posix(), byteLength=len(data), sha256=sha256(data).hexdigest())
        if mode == "wrongEntry":
            pin["sha256"] = "0"*64
        return dict(executable=sys.executable, entry=entry.as_posix(), work=work.as_posix(),
                    lockRows=[], entryPin=pin, sourceProof={})

    def spawn(*args):
        nonlocal child
        assert not target.exists()
        child = subprocess.Popen([sys.executable, "-I", "-S", "-B", "-c",
                                  "import sys; sys.stdin.buffer.read()"], stdin=subprocess.PIPE)
        return child

    def write_event(name, value):
        return {"event":name}

    providers = dict.fromkeys(classes.PROVIDER_NAMES, lambda *args: None)
    providers.update(verify_scope=verify, prepare_once=prepare, write_event=write_event)
    session = classes.ApiProbeSession(scope, budget=budget, providers=providers,
        components=dict(spawn_native=spawn, verify_after_capture=lambda process:effects.grant(session,process,Custody()),
                        HeldNativeProcess=Held, NativeReadLocks=Locks))
    try:
        # Run the unmodified session's public methods. Fixture scope does not admit PixInsight.
        session.prepare_once()
        expected = {"live":None, "wrongEntry":"API_PROBE_EFFECTS_ORIGINAL_PROCESS_OR_ENTRY",
                    "admissionDenied":"DENIED_FOR_FIXTURE", "custodyLostInStage":"CUSTODIAN_EXITED"}
        failure = None
        try:
            session.start_once()
        except (RuntimeError, ValueError) as error:
            failure = str(error)
        assert failure == expected[mode], (failure, session.state)
        assert session.state == ("RUNNING" if mode == "live" else "HOLD")
        assert session.process is child and child.poll() is None and session.start_attempted
        assert effects._token is None and not list(work.glob("*.pending"))
        if mode == "live":
            value = target.read_bytes()
            assert len(value) == 32 and sha256(value).hexdigest().encode() in (work/"entry.js").read_bytes()
        else:
            assert not target.exists()
            try:
                session.start_once()
            except ValueError as error:
                assert str(error) == "API_PROBE_FAILED_NO_RETRY"
            else:
                raise AssertionError("second start accepted")
        return {"state":session.state, "error":failure, "permitVisible":target.is_file(),
                "originalProcessRetained":True, "admissionChecks":admissions, "custodianChecks":custodian_checks}
    finally:
        if child is not None:
            child.communicate(timeout=5)


def main(scratch, output):
    verify_factory()
    modules = instantiate_sources()
    results = {}
    for mode in ("live", "wrongEntry", "admissionDenied", "custodyLostInStage"):
        with tempfile.TemporaryDirectory(dir=scratch, prefix="DSG-effects-overlay-") as directory:
            results[mode] = exercise(modules, Path(directory), mode)
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump({"schema":"BKL046_API_PROBE_R4_EFFECTS_CONSOLIDATED_LIFECYCLE_V1", "cases":results,
                   "originalSessionMethodsExecuted":True, "factoryWiringParsed":True,
                   "fullLauncherExecuted":False, "nativeAdmissionRequested":False, "pixInsightStarted":False},
                  file, sort_keys=True, indent=2)
        file.write("\n")


if __name__ == "__main__":
    main(*(Path(x).resolve() for x in sys.argv[1:]))
