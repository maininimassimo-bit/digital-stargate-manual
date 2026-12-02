"""Read-only preflight for the MARS bootstrap transition on DSG-SHARED."""
from contextlib import ExitStack
import ctypes
from hashlib import sha256
import json
from pathlib import Path
import shutil
from socket import gethostname
import subprocess
import winreg
from zipfile import ZipFile

HERE = Path(__file__).parent
DEPOT = HERE.parent
PARENT = Path("C:/Program Files")
ROOT = PARENT / "DSG-MARS-PJSR-Transition"
CONTROL = PARENT / "DSG-MARS-PJSR-1719-Control"
STAGE_ID = "bdb77fdc16f34fe98136f290772768da"
STAGE = PARENT / f"{CONTROL.name}.stage-{STAGE_ID}"
RETIRED = PARENT / f"{CONTROL.name}.probe-{STAGE_ID}"
OLD_CONTROL_ID = (9688543307937791995, 3940649674298725, 1796194212043835900)
OLD_INTENT_ID = (9688543307937791995, 1125899907193230, 1796194246385515700)
OLD_INTENT_PIN = "df05fe24426141f2cb759a66bf43bcfcace370c6ccb339575f0d75344eab9fda"
SD_PINS = {
    "qtriggerinfo": "32bb4c12960d598d331d34f772d6abbc133a93776d01751906eb3632345d20d0",
    "qfailure": "290c96b4a493a47da97aaf15659501a15a78db800166a2ffdc60601c25717a32",
    "qfailureflag": "cf30506f77b7b558632948786f5ddae9c9b3ed98507c2fc8e097b761831acb40",
    "sdshow": "cb33556f644c9cabb12b48619229fd4f4b9cdecad4c06d0fa147fe80db0b11eb",
}
MANIFEST = "a3659e695a40304d42abf1246fcb987a72ef0ed472e4040e2d905a5b4381c136"
CONFIG = "1c0352cd2fe2d500d7c7be06f90852a7bfaa61b4598b92aaf06cddbeb08c62bd"
LOCK_PIN = "5e3b4e89c008e1dfb7651cd37917682476a24cf926042f487f9de65cf144a2de"
COMPONENTS = {
    "custodia_r4": "35f7dadbd0c18d6f3ff0c384e5c35a6c0abc3a8fcf5354cc379d74e23a9c3de0",
    "acl_bootstrap": "314a54abd340c3678ecb010d475739a77f8ce83fe31e42c1e5bbefc441a21ea5",
    "r4_access": "541106cff25051bff0ccc446f462f176d72a1e797633174cc3d32fc4a8f84124",
    "lega": "c885ef5a73affff047a0abe2741df7012497c70c8c28e36ee3642ca01a5990f8",
    "intento": "a795f1ed23aded300e74980f9e7212b1b9d126f646a75a50be69b803d530e996",
}


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def module(raw, location, pin):
    need(digest(raw) == pin, "DEPLOY_PREFLIGHT_COMPONENT")
    scope = {"__file__": str(location), "__name__": "pjsr_preflight_component"}
    exec(compile(raw, str(location), "exec"), scope)
    return scope


def load(path, pin):
    return module(path.read_bytes(), path, pin)


def absence(path):
    try:
        path.lstat()
    except FileNotFoundError:
        return
    raise FileExistsError(path)


def boot_id():
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                        r"SYSTEM\CurrentControlSet\Control\Session Manager\Memory Management\PrefetchParameters") as key:
        result, _ = winreg.QueryValueEx(key, "BootId")
    return result


def verify_service(scm):
    row = scm["inspect"]()
    need(row == {"servicePresent":True, "start":3, "command":scm["command"](scm["PROBE"]),
                 "account":scm["ACCOUNT"], "serviceType":16, "errorControl":1, "state":1,
                 "pid":0, "winError":0, "serviceError":0}, "DEPLOY_PREFLIGHT_SCM_STATE")
    scm["prepare_change"](row, scm["privileges"](), "disable", CONFIG)
    for verb, pin in SD_PINS.items():
        out = subprocess.run([r"C:\Windows\System32\sc.exe", verb, scm["SERVICE"]],
                             capture_output=True, check=True, timeout=5)
        need(not out.stderr and digest(out.stdout) == pin, "DEPLOY_PREFLIGHT_SCM_" + verb.upper())
    registry = r"SYSTEM\CurrentControlSet\Services" + chr(92) + scm["SERVICE"]
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, registry) as key:
        for name in ("DependOnService", "DependOnGroup"):
            try:
                value, _ = winreg.QueryValueEx(key, name)
            except FileNotFoundError:
                continue
            need(not value, "DEPLOY_PREFLIGHT_SCM_DEPENDENCY")


def main():
    need(gethostname().upper() == "DSG-SHARED" and ctypes.WinDLL("shell32").IsUserAnAdmin(),
         "DEPLOY_PREFLIGHT_ADMIN_HOST")
    need(boot_id() == 24, "DEPLOY_PREFLIGHT_BOOT")
    scm_archive = DEPOT/"BKL046-MARS-scambio-v497/input/BKL046-MARS-PJSR-SCM-adattatore-v425.zip"
    with ZipFile(scm_archive) as source:
        scm = module(source.read("scm_limitato.py"), scm_archive,
                     "1606bc634d7502e8543e5a81fae3d4bffa5b5fadef9bd540c1bef193d66f16c4")
    bridge = load(DEPOT/"BKL046-MARS-transizione-v495/evidenza.py",
                  "ffce3e82ec613bfc689455634c43a73317b5b9e13660c003b1b156c20d0c8155")
    candidate = DEPOT/"BKL046-MARS-bootstrap-v494"
    manifest_raw = (candidate/"manifest-candidato.json").read_bytes()
    need(digest(manifest_raw) == MANIFEST, "DEPLOY_PREFLIGHT_MANIFEST")
    manifest = json.loads(manifest_raw)
    payload_bytes = sum(item["bytes"] for item in manifest["files"])
    need(manifest["configurationSha256"] == CONFIG and len(manifest["files"]) == 804
         and shutil.disk_usage(PARENT).free >= payload_bytes, "DEPLOY_PREFLIGHT_CAPACITY")
    with ExitStack() as stack:
        libs = {name: load(ROOT/f"{name}.py", pin) for name, pin in COMPONENTS.items()}
        files, acl, access = (libs[name] for name in ("custodia_r4", "acl_bootstrap", "r4_access"))
        intent, binder = libs["intento"], libs["lega"]
        def hold(path, folder, permissions=0x20001, sharing=3):
            return stack.enter_context(files["hold"](path, folder, permissions, sharing))
        def describe(handle):
            return acl["descriptor"](handle, access["sid_text"])
        _, parent_id = hold(PARENT, True)
        protected, root_id = hold(ROOT, True)
        intent["acl_required"](describe(protected), 3, True)
        lock, lock_id = hold(ROOT/"transition.lock", False, 0x80020000, 0)
        intent["acl_required"](describe(lock), 0, True)
        need(files["record_digest"](lock) == LOCK_PIN, "DEPLOY_PREFLIGHT_LOCK")
        _, control_id = hold(CONTROL, True)
        historical, historical_id = hold(CONTROL/"start-intent.json", False, 0x80020000, 1)
        need((control_id, historical_id) == (OLD_CONTROL_ID, OLD_INTENT_ID)
             and files["record_digest"](historical) == OLD_INTENT_PIN, "DEPLOY_PREFLIGHT_ORIGINAL")
        hold(CONTROL/"probe-output", True)
        for path in (STAGE, RETIRED, ROOT/"transition-intent.json"):
            absence(path)

        def read_evidence(name):
            path = CONTROL/"probe-output"/name if name == "probe-result.json" else ROOT/name
            handle, _ = hold(path, False, 0x80020000, 1)
            if path.parent == ROOT:
                intent["acl_required"](describe(handle), 0, True)
            raw, _ = binder["bounded_file"](path, 16384)
            return raw

        verify_service(scm)
        with files["production_scope"]() as r4:
            active = r4()
            evidence = bridge["probe_receipt_pin"]((candidate/"tentativo.json").read_bytes(), read_evidence,
                                                   boot_id=24, active_pin=active)
            need(r4() == active, "DEPLOY_PREFLIGHT_R4")
        verify_service(scm)
        need(boot_id() == 24, "DEPLOY_PREFLIGHT_BOOT")
        ids = {key: ":".join(map(str, value)) for key,value in
               (("programFiles",parent_id),("transitionRoot",root_id),("transitionLock",lock_id),
                ("probeRoot",control_id),("probeIntent",historical_id))}
    return {"schema":"BKL046_MARS_DEPLOYMENT_PREFLIGHT_V1", "host":"DSG-SHARED", "bootId":24,
            "identities":ids, "stagingAbsent":True, "retiredAbsent":True, "transitionIntentAbsent":True,
            "probeReceiptSha256":evidence, "r4ActiveSha256":active, "probeStopped":True,
            "bootstrapManifestSha256":MANIFEST, "bootstrapConfigurationSha256":CONFIG,
            "payloadBytes":payload_bytes, "scmChanged":False, "pixInsightStarted":False,
            "nativeAdmission":False}

if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True))