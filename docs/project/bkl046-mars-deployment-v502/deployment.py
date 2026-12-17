"""Stage and exchange the pinned MARS bootstrap without starting any process."""
from contextlib import ExitStack
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
from types import ModuleType, SimpleNamespace
from zipfile import ZipFile

HERE = Path(__file__).parent
DEPOT = HERE.parent
PREFLIGHT = DEPOT / "BKL046-MARS-preflight-v498"
FIXTURE = DEPOT / "BKL046-MARS-acl-v496"
ARCHIVES = DEPOT / "BKL046-MARS-scambio-v497/input"
HISTORICAL = DEPOT / "BKL046-MARS-bootstrap-v494/tentativo.json"
PRE_REPORT = "28491e8138bafbd788b5b3ca11c95a7246503228a314f2ea023cf9630a25f257"
PROBE_MANIFEST = "d5081a2b1cc466dac0b5333b7f9923d945f3e42947f97964ef30164e2ace9146"
DEPENDENCIES = {
    "transition": ("BKL046-MARS-PJSR-SCM-transizione-v424.zip", "transizione.py",
                   "d86b8920c43b06ace7d97c821566b1b703ca7a7a01ad986975854837a605f231"),
    "scm": ("BKL046-MARS-PJSR-SCM-adattatore-v425.zip", "scm_limitato.py",
            "1606bc634d7502e8543e5a81fae3d4bffa5b5fadef9bd540c1bef193d66f16c4"),
    "tree": ("BKL046-MARS-PJSR-SCM-scambio-albero-v430.zip", "scambia.py",
             "bd3a900c2f71d1e171dcd312c8562b12a005ab09deef0a4240b1b6e5969bfe62"),
    "compose": ("BKL046-MARS-PJSR-SCM-orchestratore-v432.zip", "orchestratore.py",
                "433dcbfd4f1b63f567c9fcb9331f44ddf44a9b0f43570cae59f4787013f7e8b2"),
}


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def checked(path, expected):
    raw = path.read_bytes()
    need(digest(raw) == expected, "DEPLOY_V499_SOURCE")
    return raw


def encode(row):
    return (json.dumps(row, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def load(name, location, raw):
    module_name = "pjsr_deploy_v499_" + name
    module = ModuleType(module_name)
    module.__file__ = str(location)
    sys.modules[module_name] = module
    exec(compile(raw, str(location), "exec"), module.__dict__)
    return module.__dict__


def dependencies():
    modules = {}
    for name, (archive_name, leaf, pin) in DEPENDENCIES.items():
        with ZipFile(ARCHIVES / archive_name) as archive:
            raw = archive.read(leaf)
        need(digest(raw) == pin, "DEPLOY_V499_COMPONENT")
        modules[name] = load(name, ARCHIVES / leaf, raw)
    return modules


def stage_payload(stage, rows, directories, archive, inputs, installation, set_acl):
    for name in sorted(directories - {""}, key=lambda item:(item.count("/"), item)):
        (stage / name).mkdir()
    overrides = {"worker-config.json":"worker-config.json", "service/service-config.json":"service-config.json"}
    for name, (size, pin) in rows.items():
        raw = ((inputs / overrides[name]).read_bytes() if name in overrides
               else archive.read("payload/" + name))
        need(len(raw) == size and digest(raw) == pin, "DEPLOY_V499_STAGE_PAYLOAD")
        with (stage / name).open("xb") as file:
            file.write(raw)
            file.flush()
            os.fsync(file.fileno())
    for name in sorted(rows.keys() | directories, key=lambda item:(item.count("/"), item), reverse=True):
        set_acl(stage/name, name in directories, name == installation["OUTPUT"], installation)


def qualify_final(outcome, transition, backend, plan, verify_scope, verify_retired, applied):
    """Report a safe terminal state if any post-enable custody readback fails."""
    if outcome["outcome"] != "BOOTSTRAP_DEMAND_STOPPED":
        return outcome
    try:
        verify_scope()
        need(applied == ["disable", "point", "enable"], "DEPLOY_V499_ACTIONS")
        need(verify_retired() == plan.probe_receipt, "DEPLOY_V499_RETIRED")
        row = backend.observe()
        need(transition["exact"](row, plan, "Demand", plan.bootstrap_config, plan.bootstrap_manifest),
             "DEPLOY_V499_FINAL_SCM")
    except (OSError, ValueError) as error:
        return {"outcome":transition["disable_if_scoped"](backend, plan),
                "phases":outcome["phases"], "reason":str(error), "postEnableReadbackFailed":True}
    return outcome


def execute(plan_sha256):
    """Report uncertainty if a verification fails while custody is being released."""
    progress = {"stageAttempted":False,"candidateIdentity":None,"actionsAttempted":[],"actionsConfirmed":[],
                "lastObservedOutcome":None}
    try:
        return apply_deployment(plan_sha256, progress)
    except Exception as error:
        if not progress["stageAttempted"]:
            raise
        # The stack has unwound; no verification or mutation relying on those locks is safe here.
        prior = progress["lastObservedOutcome"]
        return {"schema":"BKL046_MARS_BOOTSTRAP_DEPLOYMENT_RESULT_V1", "planSha256":plan_sha256,
                "outcome":{"outcome":"UNCONFIRMED","phases":prior["phases"] if prior else [],
                           "reason":str(error),"exceptionType":type(error).__name__,
                           "priorOutcome":prior["outcome"] if prior else None},
                "scmOperations":progress["actionsConfirmed"],"scmOperationsAttempted":progress["actionsAttempted"],
                "candidateIdentity":progress["candidateIdentity"],"r4ActiveSha256":None,
                "serviceStarted":False,"pixInsightStarted":False,"nativeAdmission":False}


def apply_deployment(plan_sha256, progress):
    """Call only from an independently approved, elevated entry point."""
    pre = load("preflight", PREFLIGHT / "preflight.py", checked(PREFLIGHT/"preflight.py",
               "6ea170c5993b62411c49c9a41698b72d04f0ed94c7bc3489b5ceee992ed6ab65"))
    baseline = json.loads(checked(PREFLIGHT/"riscontro.json", PRE_REPORT))
    plan_raw = checked(HERE/"piano.json", plan_sha256)
    need(plan_raw == encode(json.loads(plan_raw)), "DEPLOY_V499_PLAN")
    request = json.loads(plan_raw)
    need(request == {
        "schema":"BKL046_MARS_BOOTSTRAP_DEPLOYMENT_PLAN_V1", "host":"DSG-SHARED", "bootId":24,
        "attempt":pre["STAGE_ID"], "preflightSha256":PRE_REPORT,
        "probeTerminalSha256":baseline["probeReceiptSha256"], "r4ActiveSha256":baseline["r4ActiveSha256"],
        "manifestSha256":pre["MANIFEST"], "configurationSha256":pre["CONFIG"],
        "adapterSha256":digest(Path(__file__).read_bytes()),
        "nativeAdmission":False, "pixInsight":False, "startService":False,
    } and type(request["bootId"]) is int and all(request[key] is False for key in
            ("nativeAdmission", "pixInsight", "startService")), "DEPLOY_V499_PLAN_SCOPE")
    parent, root, control, stage, retired = (pre[name] for name in ("PARENT", "ROOT", "CONTROL", "STAGE", "RETIRED"))
    runtime = Path(sys.executable).resolve(strict=True)
    need(runtime.is_relative_to(parent/"WindowsApps")
         and not any(runtime.is_relative_to(folder) for folder in (control, stage, retired)),
         "DEPLOY_V499_EXTERNAL_RUNTIME")
    need(pre["main"]() == baseline, "DEPLOY_V499_LIVE_PREFLIGHT")
    fixture = load("acl_writer", FIXTURE/"replica_acl.py", checked(FIXTURE/"replica_acl.py",
                   "d1c2688140404a8b7f587f4f46ba51552007a42c657eacda948e75524e476a9f"))
    archive_bytes = checked(fixture["INPUT"]/"BKL046-MARS-PJSR-SCM-pacchetto-v427.zip", fixture["BASE"])
    manifest = checked(fixture["INPUT"]/"manifest-candidato.json", pre["MANIFEST"])
    acl_verifier = fixture["get_module"]("BKL046-MARS-PJSR-SCM-acl-NTFS-v459.zip", "acl_installazione.py",
                    "0a6602876aa188ee1ca87d305df7240a91c98342f5b1972d9240051418d993a8")
    installation = fixture["get_module"]("BKL046-MARS-PJSR-SCM-output-v431.zip", "albero_installato.py",
                     acl_verifier["DEPENDENCIES"]["albero_installato"])
    file_rows, directory_rows = installation["manifest_rows"](manifest, pre["MANIFEST"], pre["CONFIG"])
    bridge_path = DEPOT/"BKL046-MARS-transizione-v495/evidenza.py"
    bridge = load("evidence", bridge_path,
                  checked(bridge_path, "ffce3e82ec613bfc689455634c43a73317b5b9e13660c003b1b156c20d0c8155"))
    bootstrap = checked(HISTORICAL, bridge["BOOTSTRAP"])
    components = dependencies()
    transition, scm, tree, compose = (components[name] for name in ("transition", "scm", "tree", "compose"))
    plan = transition["Plan"](scm["PROBE"], PROBE_MANIFEST, pre["CONFIG"], pre["MANIFEST"],
                              baseline["probeReceiptSha256"], baseline["r4ActiveSha256"],
                              baseline["identities"]["transitionRoot"])
    libs = {name: pre["load"](root/f"{name}.py", pin) for name, pin in pre["COMPONENTS"].items()}
    files, acl, access = (libs[name] for name in ("custodia_r4","acl_bootstrap","r4_access"))
    intent, binder = libs["intento"], libs["lega"]
    ids = baseline["identities"]
    intent_path = root/"transition-intent.json"
    applied = progress["actionsConfirmed"]

    def as_text(ident):
        return ":".join(map(str, ident))

    def descriptor(handle):
        return acl["descriptor"](handle, access["sid_text"])

    def read_evidence(holder, name):
        path = holder/"probe-output"/name if name == "probe-result.json" else root/name
        with files["hold"](path, False, 0x80020000, 1) as (handle, _):
            if path.parent == root:
                intent["acl_required"](descriptor(handle), 0, True)
            raw, _ = binder["bounded_file"](path, 16384)
            return raw

    with ExitStack() as context:
        def hold(path, folder, permissions=0x20001, sharing=3):
            return context.enter_context(files["hold"](path, folder, permissions, sharing))
        p_handle, parent_id = hold(parent, True)
        r_handle, root_id = hold(root, True)
        l_handle, lock_id = hold(root/"transition.lock", False, 0x80020000, 0)
        need((as_text(parent_id),as_text(root_id),as_text(lock_id)) ==
             (ids["programFiles"],ids["transitionRoot"],ids["transitionLock"]), "DEPLOY_V499_ROOTS")
        intent["acl_required"](descriptor(r_handle), 3, True)
        intent["acl_required"](descriptor(l_handle), 0, True)
        need(files["record_digest"](l_handle) == pre["LOCK_PIN"], "DEPLOY_V499_LOCK")
        r4 = context.enter_context(files["production_scope"]())

        def verify_scope():
            need(pre["boot_id"]() == 24 and r4() == plan.r4_active, "DEPLOY_V499_R4_BOOT")
            files["verify_identity"](parent, True, parent_id, p_handle)
            files["verify_identity"](root, True, root_id, r_handle)
            intent["acl_required"](descriptor(r_handle), 3, True)
            intent["acl_required"](descriptor(l_handle), 0, True)
            return plan.r4_active

        def verify_probe(holder):
            need(as_text(tree["identity"](holder)) == ids["probeRoot"], "DEPLOY_V499_PROBE_ROOT")
            with files["hold"](holder/"start-intent.json", False, 0x80020000, 1) as (handle, ident):
                need(as_text(ident) == ids["probeIntent"]
                     and files["record_digest"](handle) == pre["OLD_INTENT_PIN"], "DEPLOY_V499_PROBE_INTENT")
            return bridge["probe_receipt_pin"](bootstrap, lambda name:read_evidence(holder, name),
                                              boot_id=pre["boot_id"](), active_pin=verify_scope())

        verify_scope()
        for path in (stage, retired, intent_path):
            pre["absence"](path)
        pre["verify_service"](scm)
        need(verify_probe(control) == plan.probe_receipt, "DEPLOY_V499_PROBE")
        progress["stageAttempted"] = True
        stage.mkdir()
        with ZipFile(BytesIO(archive_bytes)) as archive:
            stage_payload(stage, file_rows, directory_rows, archive, fixture["INPUT"],
                          installation, fixture["set_acl"])
        stage_id = tree["identity"](stage)
        progress["candidateIdentity"] = as_text(stage_id)
        transition_intent = {
            "oldConfig":plan.probe_config, "newConfig":plan.bootstrap_config,
            "oldManifest":plan.probe_manifest, "newManifest":plan.bootstrap_manifest,
            "probeReceipt":plan.probe_receipt, "r4Active":plan.r4_active, "attempt":pre["STAGE_ID"],
            "bootId":24, "protectedRootIdentity":plan.root_identity,
        }

        def read_intent():
            with files["hold"](intent_path, False, 0x80020000, 1) as (handle, _):
                intent["acl_required"](descriptor(handle), 16, False)
                return intent["readback"](root, transition_intent, acl["object_id"])

        def publish_intent():
            verify_scope()
            expected = intent["create"](root, transition_intent)
            need(read_intent() == expected, "DEPLOY_V499_INTENT")
            return expected

        def verify_payload(path, manifest_pin, configuration_pin):
            verify_scope()
            need(path in (stage, control) and tree["identity"](path) == stage_id, "DEPLOY_V499_CANDIDATE_ROOT")
            if path == control:
                need(verify_probe(retired) == plan.probe_receipt, "DEPLOY_V499_RETIRED")
            return acl_verifier["verify_under_handles"](
                path, manifest, manifest_pin, configuration_pin, installation=installation, handles=files,
                native_descriptor=acl["descriptor"], sid_text=access["sid_text"])

        def inspect_scm():
            verify_scope()
            for verb, pin in pre["SD_PINS"].items():
                msg = subprocess.run([r"C:\Windows\System32\sc.exe", verb, scm["SERVICE"]],
                                     capture_output=True, check=True, timeout=5)
                need(msg.stderr == b"" and digest(msg.stdout) == pin, "DEPLOY_V499_SCM_READBACK")
            return scm["inspect"]()

        def apply_scm(action, config, **kwargs):
            row = inspect_scm()
            need(row["state"] == 1 and row["pid"] == 0 and row["winError"] == row["serviceError"] == 0,
                 "DEPLOY_V499_SCM_RUNNING")
            progress["actionsAttempted"].append(action)
            result = scm["apply"](action, config, **kwargs)
            applied.append(action)
            return result

        custody = SimpleNamespace(root_identity=lambda:as_text(root_id), prove_retained_r4=verify_scope,
              probe_receipt_pin=lambda:verify_probe(control), publish_intent=publish_intent, read_intent=read_intent)
        bounded_scm = dict(scm, inspect=inspect_scm, apply=apply_scm)
        backend = compose["Backend"](plan, transition=transition, scm=bounded_scm, tree=tree,
            installation=verify_payload, custody=custody, parent=parent, attempt=pre["STAGE_ID"])
        outcome = transition["transition"](backend, plan)
        outcome = qualify_final(outcome, transition, backend, plan, verify_scope,
                                lambda: verify_probe(retired), applied)
        progress["lastObservedOutcome"] = outcome
        return {"schema":"BKL046_MARS_BOOTSTRAP_DEPLOYMENT_RESULT_V1", "planSha256":plan_sha256,
                "outcome":outcome,"scmOperations":applied,"scmOperationsAttempted":progress["actionsAttempted"],
                "candidateIdentity":as_text(stage_id),
                "r4ActiveSha256":plan.r4_active,"serviceStarted":False,"pixInsightStarted":False,
                "nativeAdmission":False}