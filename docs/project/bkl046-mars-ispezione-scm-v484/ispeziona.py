"""Read-only inventory of the retained MARS probe after the boot boundary."""
import ast
import base64
from contextlib import ExitStack
import ctypes
from hashlib import sha256
import json
from pathlib import Path
from socket import gethostname
import subprocess
import winreg


HERE = Path(__file__).parent
DEPOT = Path("C:/Users/DSGSetup/Documents/ChatGPT/ADR/BKL046-MARS-ripresa-portatile-v478")
ROOT = Path("C:/Program Files/DSG-MARS-PJSR-Transition")
CONTROL = Path("C:/Program Files/DSG-MARS-PJSR-1719-Control")
SC, SERVICE = Path("C:/Windows/System32/sc.exe"), "DSGMarsPjsrIssuer"
VERIFY = "cb16dd9d3f033bffa0b9db8b4876c1b61167af803f47f8d3670c5a689a52bd3c"
CROSS_BOOT = "82caf771cb8d6e16db52400b4e29516e922956cccdb6ea7e7a3970e8a22145b6"
MANIFEST = "5f0235badaeaa3b315b9b5221f02115aa0212a3b202cdd774666ce575f0833b8"
RUNNER = "01da3ba99c124a1bf7086faca35b900dc164931d955fd91ea811c0379f5f0a10"
INTENT = "df05fe24426141f2cb759a66bf43bcfcace370c6ccb339575f0d75344eab9fda"
ACTIVE = "8928901db1f608b24d46a610f5707625073d586c0977b2129ccfc5321fe64a5a"
CONTROL_ID = (9688543307937791995, 3940649674298725, 1796194212043835900)
INTENT_ID = (9688543307937791995, 1125899907193230, 1796194246385515700)
PROBE = "f87a5b23f8aaf05be366a4af2eab229f7e615b52f13e761a25a761a16c837fd1"
MARKERS = ("probe-dispatch.json", "probe-terminal.json")
RESULT = "probe-result.json"


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def pinned(path, pin):
    raw = path.read_bytes()
    need(sha256(raw).hexdigest() == pin, "PJSR_POSTBOOT_INPUT_PIN")
    return raw


def verified_scm():
    """Load only the reviewed status/configuration checks from the v470 source."""
    tree = ast.parse(pinned(DEPOT / "riprendi_sonda.py", RUNNER))
    constants = {}
    function = None
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            key = node.targets[0].id
            if key in ("INITIAL", "SERVICE_CHECKS"):
                constants[key] = ast.literal_eval(node.value)
        if isinstance(node, ast.FunctionDef) and node.name == "verify_service":
            function = node
    need(function is not None and constants.keys() == {"INITIAL", "SERVICE_CHECKS"} and
         set(constants["SERVICE_CHECKS"]) == {"qtriggerinfo", "qfailure", "qfailureflag", "sdshow"},
         "PJSR_POSTBOOT_SCM_SCOPE")
    # The reviewed v470 source pins the ordinary token's DACL-only output.
    # This inspector requires elevation; pin the full observed DACL and SACL.
    # This is a boot-24 observation, not an attestation of the old audit policy.
    need(constants["SERVICE_CHECKS"]["sdshow"] ==
         "dafdec3f374dfc53918ac25d920029bbb8d4acdebdbd321de1e576312fe11643",
         "PJSR_POSTBOOT_SCM_ORDINARY_BASELINE")
    constants["SERVICE_CHECKS"]["sdshow"] = (
        "cb33556f644c9cabb12b48619229fd4f4b9cdecad4c06d0fa147fe80db0b11eb")
    env = {**constants, "CONTROL": CONTROL, "SC": SC, "SERVICE": SERVICE,
           "subprocess": subprocess, "winreg": winreg, "sha256": sha256, "need": need}
    exec(compile(ast.Module(body=[function], type_ignores=[]), "v470-verify-service", "exec"), env)
    return env["verify_service"]


def read_before():
    source = r"""
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$env:PSModulePath = Join-Path $PSHOME 'Modules'
$base='C:\Users\DSGSetup\Documents\ChatGPT\ADR\BKL046-MARS-ripresa-portatile-v478'
$b=[IO.File]::ReadAllBytes((Join-Path $base 'Verifica-Sonda-da-Archivio.ps1'))
$s=[Security.Cryptography.SHA256]::Create()
try{$h=[BitConverter]::ToString($s.ComputeHash($b)).Replace('-','').ToLowerInvariant()}
finally{$s.Dispose()}
if($h -cne 'VERIFY_PIN'){throw 'PJSR_POSTBOOT_READBACK_PIN'}
$reader=[scriptblock]::Create([Text.UTF8Encoding]::new($false,$true).GetString($b))
& $reader -Mode Before -ArchiveRoot (Join-Path $base 'archivi')
""".replace("VERIFY_PIN", VERIFY)
    encoded = base64.b64encode(source.encode("utf-16le")).decode("ascii")
    ps = r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe"
    out = subprocess.run([ps, "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded],
                         capture_output=True, timeout=60, check=True)
    record = json.loads(out.stdout)
    need(record["filesVerified"] == 800 and record["canonicalUnchanged"] is True and
         record["serviceStopped"] is True and record["started"] is False, "PJSR_POSTBOOT_BEFORE")
    return record["filesVerified"]


def absence(path):
    try:
        path.lstat()
    except FileNotFoundError:
        return True
    return False


def inventory():
    need(gethostname().upper() == "DSG-SHARED" and ctypes.WinDLL("shell32").IsUserAnAdmin(),
         "PJSR_POSTBOOT_ADMIN")
    history = json.loads(pinned(HERE / "riavvio-v481.json", CROSS_BOOT))
    need(history["previousApprovedBootId"] == 23 and history["currentBootId"] == 24 and
         history["existingIntentSha256"] == INTENT and history["r4Records"]["active"] == ACTIVE and
         history["previousBootWithoutStartProven"] is False, "PJSR_POSTBOOT_HISTORY")
    manifest = json.loads(pinned(DEPOT / "manifest.json", MANIFEST))["files"]
    by_name = {row["name"]: row for row in manifest}
    need(len(by_name) == len(manifest) == 14, "PJSR_POSTBOOT_COMPONENTS")
    libraries = {}
    for stem in ("custodia_r4", "acl_bootstrap", "r4_access", "intento", "ricevuta", "osserva-servizio"):
        leaf = stem+".py"
        file = ROOT / leaf
        raw = pinned(file, by_name[leaf]["sha256"])
        state = {"__file__": str(file), "__name__": "pjsr_postboot_readonly"}
        exec(compile(raw, str(file), "exec"), state)
        libraries[stem] = state
    files, acl, access = (libraries[name] for name in ("custodia_r4", "acl_bootstrap", "r4_access"))
    scope = libraries["intento"]
    service = libraries["osserva-servizio"]
    get_boot = lambda: libraries["ricevuta"]["current_process"]()["bootId"]
    describe = lambda h: acl["descriptor"](h, access["sid_text"])
    scm = verified_scm()
    with ExitStack() as stack:
        hold = lambda p, folder, permissions, sharing: stack.enter_context(files["hold"](p, folder, permissions, sharing))
        hold(ROOT.parent, True, 0x20001, 3)
        root, _ = hold(ROOT, True, 0x20001, 3)
        scope["acl_required"](describe(root), 3, True)
        lock, _ = hold(ROOT / "transition.lock", False, 0x80020000, 0)
        scope["acl_required"](describe(lock), 0, True)
        need(files["record_digest"](lock) == by_name["transition.lock"]["sha256"], "PJSR_POSTBOOT_LOCK_PIN")
        control, observed_control = hold(CONTROL, True, 0x20001, 3)
        record, observed_intent = hold(CONTROL / "start-intent.json", False, 0x80020000, 1)
        need((observed_control, observed_intent) == (CONTROL_ID, INTENT_ID) and
             files["record_digest"](record) == INTENT, "PJSR_POSTBOOT_IDENTITY")
        output = CONTROL / "probe-output"
        hold(output, True, 0x20001, 3)
        names = {path.name for path in ROOT.iterdir()}
        need(set(by_name) <= names <= set(by_name) | set(MARKERS), "PJSR_POSTBOOT_INVENTORY")
        for leaf, row in by_name.items():
            if leaf == "transition.lock":
                continue
            handle, _ = hold(ROOT / leaf, False, 0x80020000, 1)
            scope["acl_required"](describe(handle), 0, True)
            need(sha256((ROOT / leaf).read_bytes()).hexdigest() == row["sha256"],
                 "PJSR_POSTBOOT_COMPONENT_DRIFT")
        record_paths = {name: ROOT/name for name in MARKERS} | {RESULT: output/RESULT}
        initial = {name: absence(path) for name, path in record_paths.items()}
        need(get_boot() == 24, "PJSR_POSTBOOT_CHANGED_AGAIN")
        scm(service, {"PROBE": PROBE})
        with files["production_scope"]() as r4:
            active = r4()
            need(active == ACTIVE, "PJSR_POSTBOOT_R4_PIN")
        verified = read_before() if all(initial.values()) else None
        need(get_boot() == 24 and initial == {name: absence(path) for name, path in record_paths.items()},
             "PJSR_POSTBOOT_OBSERVATION_DRIFT")
        scm(service, {"PROBE": PROBE})
        with files["production_scope"]() as r4:
            need(r4() == ACTIVE, "PJSR_POSTBOOT_R4_PIN")
    return {"schema": "BKL046_MARS_POSTBOOT_INSPECTION_ONLY_V2", "bootId": 24,
            "intentSha256": INTENT, "previousObservationSha256": CROSS_BOOT,
            "observedAbsent": initial, "installedFilesVerified": verified,
            "r4ActiveSha256": ACTIVE, "auditPolicyBeforeBoot24Verified": False, "previousBootWithoutStartProven": False,
            "dispatchAuthorized": False, "serviceStarted": False, "pixInsightStarted": False}


if __name__ == "__main__":
    print(json.dumps(inventory(), sort_keys=True))
