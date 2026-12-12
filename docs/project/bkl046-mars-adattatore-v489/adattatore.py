"""Protected Windows adapter for the reviewed MARS recovery transaction."""
from hashlib import sha256
from pathlib import Path
from socket import gethostname
import subprocess
from uuid import UUID

HERE = Path(__file__).parent
DEPOT = HERE.parent
OLD = DEPOT / "BKL046-MARS-ripresa-portatile-v478"
ROOT = Path("C:/Program Files/DSG-MARS-PJSR-Transition")
CONTROL = Path("C:/Program Files/DSG-MARS-PJSR-1719-Control")
SC = Path("C:/Windows/System32/sc.exe")
SERVICE = "DSGMarsPjsrIssuer"
CONTROL_ID = (9688543307937791995, 3940649674298725, 1796194212043835900)
INTENT_ID = (9688543307937791995, 1125899907193230, 1796194246385515700)
BEFORE_SHA = "509af78987e722866cdf7f3b13828fc2a973f4c176539e74c84d161cf82aceae"


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def load(path, pin, location=None):
    raw = path.read_bytes()
    need(sha256(raw).hexdigest() == pin, "RECOVERY_ADAPTER_COMPONENT")
    scope = {"__file__": str(location or path), "__name__": "pjsr_recovery_component"}
    exec(compile(raw, str(path), "exec"), scope)
    return scope


def run(candidate_pin, attempt_id, inspection_raw, audit_raw):
    """Call from a separately approved and pinned host entry point."""
    transaction = load(DEPOT / "BKL046-MARS-runner-v487/transazione.py",
                       "427680c7666c91b14fedfc69e4dd6028e9d0d371406ca07aeea5c64e133aaded")
    reader = load(DEPOT / "BKL046-MARS-lettore-v488/verifica_ricevuta.py",
                  "a5d892f02c4b713699485cbbc9502fdc7bbc06afe0be5a42e4181122b468c474")
    contract = load(DEPOT / "BKL046-MARS-ripresa-identita-v486/contratto.py",
                    "3a3f257709e274da3a4fd86c231846d2d891f0e344bf93293f5991f2e93be9b7")
    design = contract["record_candidate"](inspection_raw, audit_raw, UUID(attempt_id))
    encoded = transaction["encode"](design)
    need(sha256(encoded).hexdigest() == candidate_pin
         and design["inspectionSha256"] == BEFORE_SHA, "RECOVERY_ADAPTER_DESIGN_PIN")

    base = load(ROOT / "avvia_sonda.py", "ab6e10369537dc1d6af85dfe2471dfa1190e21c451d86396e75f2a01833377de")
    need(gethostname().upper() == design["host"] and base["shell"].IsUserAnAdmin(), "RECOVERY_ADAPTER_HOST")
    after = load(OLD / "portatile.py", "b7862256f5aff4c5bbbdd4ba7a228587db8f5b4bf372b3a3e66cc670937cb616")
    boundary = load(OLD / "confine.py", "2f05b27387a0580017ef54416f4c420848b41c9ad4fafeabc4601ff00fef4254")
    watch = load(OLD / "osservatore_scm.py", "b38a5c8a3f43115a5c1eac649c51b8f88dbc85017e874db137f8e39b5f955ef9",
                 ROOT / "osservatore_scm.py")
    inspector = load(DEPOT / "BKL046-MARS-ispezione-SCM-v484/ispeziona.py",
                     "ec67a53b29dc3de3659e7e859037bcda15792bc500604875e28c747d010a16bc")
    libs = {name: base["component"](name, pin) for name, pin in base["PINS"].items()}
    service = base["component"]("osserva-servizio", watch["PINS"]["osserva-servizio.py"])
    verify_scm = inspector["verified_scm"]()
    files, acl, access = (libs[name] for name in ("custodia_r4", "acl_bootstrap", "r4_access"))
    scope, binder, receipts = (libs[name] for name in ("intento", "lega", "ricevuta_osservata"))
    current_process = libs["ricevuta"]["current_process"]
    now = libs["preosservazione"]["now_filetime"]
    describe = lambda handle: acl["descriptor"](handle, access["sid_text"])
    boot = design["observedBootId"]
    intent = CONTROL / "start-intent.json"
    output = CONTROL / "probe-output"
    report = CONTROL / receipts["TARGET_RESULT"]
    marker = ROOT / receipts["DISPATCH"]
    terminal = ROOT / receipts["EVIDENCE"]
    require_active = design["activeAndAcquiredSha256"]

    def read_admin(path):
        with files["hold"](path, False, 0x80020000, 1) as (handle, _):
            scope["acl_required"](describe(handle), 0, True)
            raw, _ = binder["bounded_file"](path, 16384)
            return raw

    with files["hold"](ROOT, True, 0x20001, 3) as (directory, _):
        scope["acl_required"](describe(directory), 3, True)
        with scope["lock_existing"](ROOT, acl, lambda handle: scope["acl_required"](describe(handle), 0, True)):
            with files["hold"](CONTROL, True, 0x20001, 3) as (control, cid), \
                 files["hold"](intent, False, 0x80020000, 1) as (record, iid), \
                 files["hold"](output, True, 0x20001, 3):
                need((cid, iid) == (CONTROL_ID, INTENT_ID), "RECOVERY_ADAPTER_OBJECT")
                checks = {}

                def stable():
                    files["verify_identity"](CONTROL, True, cid, control)
                    files["verify_identity"](intent, False, iid, record)
                    need(current_process()["bootId"] == boot
                         and files["record_digest"](record) == design["historicalIntentSha256"],
                         "RECOVERY_ADAPTER_BOOT_INTENT")

                def preconditions():
                    stable()
                    verify_scm(service, watch)
                    with files["production_scope"]() as r4:
                        need(r4() == require_active, "RECOVERY_ADAPTER_R4")
                    return receipts["prerequisites"](CONTROL, ROOT, binder)

                def bind_boundaries(before_marker, before_start):
                    checks.update(marker=before_marker, start=before_start)

                def observe(start):
                    return boundary["run_guarded"](watch["protected_watch"], start, validate=preconditions,
                                                  bind_boundaries=bind_boundaries, filetime=now)

                def publish(path, raw):
                    if path == marker:
                        checks["marker"]()
                        return receipts["publish_exclusive"](path, raw, base["create_admin_file"], read_admin)
                    need(path == terminal, "RECOVERY_ADAPTER_RECEIPT_PATH")
                    with files["hold"](report, False, 0x80020000, 1):
                        actual, _ = binder["bounded_file"](report, 16384)
                        reader["verify"](encoded, read_admin(marker), raw, actual,
                                         terminal_sha256=sha256(raw).hexdigest(),
                                         service=SERVICE, manifest_sha256=binder["PROBE"])
                        with files["production_scope"]() as r4:
                            need(r4() == require_active, "RECOVERY_ADAPTER_R4")
                            stable()
                            return receipts["publish_exclusive"](path, raw, base["create_admin_file"], read_admin)

                def before_start():
                    stable()
                    verify_scm(service, watch)
                    receipts["absent"](terminal)
                    receipts["absent"](report)
                    with files["production_scope"]() as r4:
                        need(r4() == require_active, "RECOVERY_ADAPTER_R4")

                def dispatch():
                    checks["start"]()
                    subprocess.run([str(SC), "start", SERVICE], capture_output=True, check=True, timeout=15)

                def bind_result(earliest, observation, observed_boot, stop):
                    verified = after["portable_after"](earliest)
                    return binder["read_and_bind"](CONTROL, verified, observation, boot_id=observed_boot,
                                                   observed_stop=stop)

                preconditions()
                need(inspector["read_before"]() == 800, "RECOVERY_ADAPTER_BEFORE")
                with watch["debug_scope"]():
                    pass
                pin = transaction["run"](ROOT, design, prerequisites=preconditions,
                                         guard_before_marker=stable, guard_before_start=before_start,
                                         guard_before_terminal=stable, observe=observe, dispatch=dispatch,
                                         bind_result=bind_result, publish=publish, read=read_admin)
                with files["hold"](report, False, 0x80020000, 1), files["production_scope"]() as r4:
                    need(r4() == require_active, "RECOVERY_ADAPTER_R4")
                    stable()
                    actual, _ = binder["bounded_file"](report, 16384)
                    return reader["verify"](encoded, read_admin(marker), read_admin(terminal), actual,
                                            terminal_sha256=pin, service=SERVICE, manifest_sha256=binder["PROBE"])