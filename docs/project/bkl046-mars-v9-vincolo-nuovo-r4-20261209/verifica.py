"""Read-only comparison of MARS orientation v9 and the prospective R4 interface."""
import ast
from contextlib import redirect_stderr
from hashlib import sha256
import importlib.util
import io
import json
import os
from pathlib import Path
import sys
import winreg


bridge, signed_subject, common = (Path(arg).resolve() for arg in sys.argv[1:])
operation = "BKL046_MARS_ZTF_ORIENTATION_ONLY"


def digest(raw):
    return sha256(raw).hexdigest()


def read(path, expected):
    raw = path.read_bytes()
    assert digest(raw) == expected, path.name
    return raw


controller = bridge / "probe/controlla_sonda.py"
controller_pin = "c4d128f825ec3483b7798950123f90ae9af2ababd4e26f29450a7c027c527d58"
tree = ast.parse(read(controller, controller_pin))
pins_node, = [node for node in tree.body if isinstance(node,ast.Assign)
              and isinstance(node.targets[0],ast.Name) and node.targets[0].id=="PINS"]
pins = ast.literal_eval(pins_node.value)
method, = [node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name=="installation"]
old_root = Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1")
expected_subject = "fbce844c1f50bee0805ffdd030840171926cdf7187f9b8df0b2cc9564d23059b"
subject = json.loads(read(signed_subject,expected_subject))
assert subject["operation"] == operation and subject["r4ManifestSha256"] == pins["MANIFEST-R4.json"]


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


scope = dict(os=os,Path=Path,R4=old_root,PINS=pins,sha256=sha256,require=require,OPERATION=operation)
exec(compile(ast.Module(body=[method],type_ignores=[]),str(controller),"exec"),scope)
old_argv = scope["installation"](sys.executable)
assert old_argv[5:] == ["--milestone","BKL-046","--operation",operation,"--guardian","--identity-v2"]
guardian = common / "pacchetto/coordinator.py"
guardian_pin = "8236e2989a94d2b3ac20c02cbcb4e3e2c8b524e3db0f5d6dd9fb7dacb3c86f0b"
read(guardian,guardian_pin)
manifest_pin = digest((common / "MANIFEST-R4.proposto.json").read_bytes())
adapter_pin = digest((common / "pacchetto/original-parent-adapter.cjs").read_bytes())
draft = common / "CURRENT.proposto.json"
draft_pin = digest(draft.read_bytes())
candidate_pins = {"CURRENT.json":draft_pin,"MANIFEST-R4.json":manifest_pin,
                  "coordinator.py":guardian_pin,"original-parent-adapter.cjs":adapter_pin}
assert all(candidate_pins[name] != pins[name] for name in pins)

try:
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r"SOFTWARE\DigitalStarGate\PixInsight\R4",
                        access=winreg.KEY_READ) as key:
        winreg.QueryValueEx(key,"RegistryIdentity")
except FileNotFoundError:
    registry_binding = "ABSENT"
except PermissionError:
    registry_binding = "ACCESS_DENIED"
else:
    registry_binding = "PRESENT"

loader = importlib.util.spec_from_file_location("mars_r4_cli_fixture", guardian)
module = importlib.util.module_from_spec(loader)
sys.modules[loader.name] = module
loader.loader.exec_module(module)
calls, policy = [], object()


def registry_pin(value):
    calls.append(("registry",value))
    assert value == draft_pin
    return policy


def serve_fixture(milestone, op, **options):
    calls.append(("serve",milestone,op))
    assert milestone == "BKL-046" and op == operation
    assert options == {"share_launch_custody":False,"registry_scope":policy}
    return 17


module.installed_registry_scope = registry_pin
module.serve = serve_fixture


def cli(args):
    sys.argv = [str(guardian),*args]
    return module.main()


stderr = io.StringIO()
try:
    with redirect_stderr(stderr):
        cli(old_argv[5:])
except SystemExit as exc:
    assert exc.code == 2 and "--registry-current-sha256" in stderr.getvalue()
else:
    raise AssertionError("Previous launcher invocation accepted")
assert calls == []
new_argv = old_argv[5:] + ["--registry-current-sha256",draft_pin]
assert cli(new_argv) == 17
assert calls == [("registry",draft_pin),("serve","BKL-046",operation)]
try:
    cli(new_argv + ["--launch-custody-v1","--archive-root-id-v1","1:1"])
except ValueError as exc:
    assert str(exc) == "GUARDIAN_ARCHIVE_MODE_SCOPE"
else:
    raise AssertionError("R11 archive mode accepted for BKL-046")
assert calls[-1] == ("registry",draft_pin)

print(json.dumps(dict(operation=operation, historicalSubjectSha256=expected_subject,
                      installedPins=pins, candidatePins=candidate_pins, liveRegistryBinding=registry_binding,
                      legacyInvocationRejectedBeforeRegistry=True, scopedOrientationReachedStub=True,
                      bkl051ArchiveModeRejected=True, tokenScope="DRAFT_PIN_USED_ONLY_IN_FIXTURE",
                      actualAdmissionRequested=False, pixInsightStarted=False),sort_keys=True))
