"""Exercise the actual NTFS exchange on new fixtures. SCM actions are simulated."""
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import tempfile
from types import ModuleType, SimpleNamespace
from zipfile import ZipFile

HERE = Path(__file__).parent
DEPOT = HERE.parent
ATTEMPT = "bdb77fdc16f34fe98136f290772768da"
PROBE_MANIFEST = "d5081a2b1cc466dac0b5333b7f9923d945f3e42947f97964ef30164e2ace9146"
TERMINAL = "61d9d47a0e53e1f09abee864e726db33e0ad2781f17bf61cf6c63d7436174e7a"
ACTIVE = "8928901db1f608b24d46a610f5707625073d586c0977b2129ccfc5321fe64a5a"


def checked(path, pin):
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == pin
    return raw


def execute(name, file, raw):
    module = ModuleType(name)
    sys.modules[name] = module
    module.__file__ = str(file)
    exec(compile(raw, str(file), "exec"), module.__dict__)
    return module.__dict__


def module(archive, file, pin):
    with ZipFile(HERE / "input" / archive) as source:
        raw = source.read(file)
    assert sha256(raw).hexdigest() == pin
    return execute("pjsr_" + Path(file).stem, HERE/file, raw)


def main():
    assert ctypes.WinDLL("shell32").IsUserAnAdmin()
    move = module("BKL046-MARS-PJSR-SCM-scambio-albero-v430.zip", "scambia.py",
                  "bd3a900c2f71d1e171dcd312c8562b12a005ab09deef0a4240b1b6e5969bfe62")
    scm = module("BKL046-MARS-PJSR-SCM-adattatore-v425.zip", "scm_limitato.py",
                 "1606bc634d7502e8543e5a81fae3d4bffa5b5fadef9bd540c1bef193d66f16c4")
    transition = module("BKL046-MARS-PJSR-SCM-transizione-v424.zip", "transizione.py",
                        "d86b8920c43b06ace7d97c821566b1b703ca7a7a01ad986975854837a605f231")
    orchestrate = module("BKL046-MARS-PJSR-SCM-orchestratore-v432.zip", "orchestratore.py",
                         "433dcbfd4f1b63f567c9fcb9331f44ddf44a9b0f43570cae59f4787013f7e8b2")
    path = DEPOT / "BKL046-MARS-acl-v496/replica_acl.py"
    acl_fixture = execute("fixture_acl", path, checked(path, "d1c2688140404a8b7f587f4f46ba51552007a42c657eacda948e75524e476a9f"))
    path = DEPOT / "BKL046-MARS-transizione-v495/evidenza.py"
    bridge = execute("pjsr_evidence", path, checked(path, "ffce3e82ec613bfc689455634c43a73317b5b9e13660c003b1b156c20d0c8155"))
    acl = acl_fixture["get_module"]("BKL046-MARS-PJSR-SCM-acl-NTFS-v459.zip", "acl_installazione.py",
                                    "0a6602876aa188ee1ca87d305df7240a91c98342f5b1972d9240051418d993a8")
    deps = {name: acl_fixture["get_module"](acl_fixture["V465"], f"payload/{name}.py", acl["DEPENDENCIES"][name])
            for name in ("custodia_r4", "acl_bootstrap", "r4_access")}
    tree = acl_fixture["get_module"]("BKL046-MARS-PJSR-SCM-output-v431.zip", "albero_installato.py",
                                     acl["DEPENDENCIES"]["albero_installato"])
    m_pin, c_pin = (acl_fixture[key] for key in ("MANIFEST", "CONFIG"))
    inputs = acl_fixture["INPUT"]
    manifest = checked(inputs/"manifest-candidato.json", m_pin)
    records, directories = tree["manifest_rows"](manifest, m_pin, c_pin)
    program = inputs/"BKL046-MARS-PJSR-SCM-pacchetto-v427.zip"
    checked(program, acl_fixture["BASE"])
    working = DEPOT / "BKL046-MARS-riscontro-reale-v493"
    attempt = checked(DEPOT/"BKL046-MARS-bootstrap-v494/tentativo.json", bridge["BOOTSTRAP"])
    handle = deps["custodia_r4"]["hold"]
    cases = []
    for mode in ("success", "interrupted"):
        with tempfile.TemporaryDirectory(prefix="mars-move-replica-", dir=HERE) as name, ZipFile(program) as package:
            parent = Path(name).resolve(strict=True)
            old = parent/move["CONTROL"]
            stage = parent/f"{move['CONTROL']}.stage-{ATTEMPT}"
            retired = parent/f"{move['CONTROL']}.probe-{ATTEMPT}"
            old.mkdir()
            stage.mkdir()
            acl_fixture["populate"](stage, records, directories, package, tree)
            for leaf in ("probe-dispatch.json", "probe-terminal.json", "probe-result.json"):
                (old/leaf).write_bytes((working/leaf).read_bytes())
            lock = parent / "transition.lock"
            lock.touch(exist_ok=False)
            root_id = ":".join(map(str, move["identity"](parent)))
            plan = transition["Plan"](scm["PROBE"], PROBE_MANIFEST, c_pin, m_pin, TERMINAL, ACTIVE, root_id)
            row = dict(servicePresent=True, command=scm["command"](plan.probe_config), account=scm["ACCOUNT"],
                       serviceType=16, errorControl=1, start=3, state=1, pid=0, winError=0, serviceError=0)
            restrictions = dict(ServiceSidType=3, RequiredPrivileges=["SeChangeNotifyPrivilege"])
            events, verified, renames = [], [], []
            intent_path = parent / "transition-intent.json"

            def apply(kind, config, **kwargs):
                change = scm["prepare_change"](row, restrictions, kind, config, **kwargs)
                events.append(kind)
                if change["start"] != scm["NO_CHANGE"]:
                    row["start"] = change["start"]
                if change["command"]:
                    row["command"] = change["command"]

            def read_probe():
                return bridge["probe_receipt_pin"](attempt, lambda leaf:(old/leaf).read_bytes(),
                                                   boot_id=24, active_pin=ACTIVE)

            def publish_intent():
                raw = (json.dumps({"fixture": mode, "attempt": ATTEMPT, "probe": TERMINAL,
                                   "active": ACTIVE, "bootstrap": m_pin}, sort_keys=True) + "\n").encode()
                with intent_path.open("xb") as file:
                    file.write(raw)
                    file.flush()
                    os.fsync(file.fileno())
                return sha256(raw).hexdigest()

            def verify_payload(path, digest, config):
                result = acl["verify_under_handles"](
                    path, manifest, digest, config, installation=tree, handles=deps["custodia_r4"],
                    native_descriptor=deps["acl_bootstrap"]["descriptor"], sid_text=deps["r4_access"]["sid_text"])
                verified.append((path == old, result["filesVerified"], result["securityDescriptorsVerified"]))
                return result

            original_rename = move["rename"]
            def rename(src, dst):
                if mode == "interrupted" and renames:
                    raise OSError("fixture stopped after the first rename")
                original_rename(src, dst)
                renames.append((src.name, dst.name))

            custody = SimpleNamespace(root_identity=lambda:root_id, prove_retained_r4=lambda:ACTIVE,
                                      probe_receipt_pin=read_probe, publish_intent=publish_intent,
                                      read_intent=lambda:sha256(intent_path.read_bytes()).hexdigest())
            model = dict(scm, inspect=lambda: row.copy(), privileges=lambda: restrictions, apply=apply)
            move["rename"] = rename
            try:
                with handle(parent, True, 0x81, 3), handle(lock, False, 0x80000000, 0):
                    try:
                        with handle(lock, False, 0x80000000, 0):
                            raise AssertionError("duplicate lock acquired")
                    except OSError as exc:
                        assert exc.winerror == 32
                    backend = orchestrate["Backend"](plan, transition=transition, scm=model, tree=move,
                                                     installation=verify_payload, custody=custody,
                                                     parent=parent, attempt=ATTEMPT)
                    observed = transition["transition"](backend, plan)
            finally:
                move["rename"] = original_rename
            assert sha256((retired/"probe-terminal.json").read_bytes()).hexdigest() == TERMINAL
            assert (retired/"probe-result.json").read_bytes() == (working/"probe-result.json").read_bytes()
            assert intent_path.is_file()
            if mode == "success":
                assert observed["outcome"] == "BOOTSTRAP_DEMAND_STOPPED" and len(renames) == 2
                assert events == ["disable","point","enable"] and row["start"] == 3 and not stage.exists()
                assert len(verified) >= 2 and verified[0] == (False, 804, 866) and all(check == (True,804,866) for check in verified[1:])
            else:
                assert observed["outcome"] == "DISABLED" and len(renames) == 1
                assert events == ["disable"] and row["start"] == 4 and stage.is_dir() and not old.exists()
                assert verified == [(False, 804, 866)]
            cases.append({"case":mode, "outcome":observed["outcome"], "realRenames":len(renames),
                          "simulatedActions":events, "aclReadbacks":len(verified), "duplicateLockWin32":32})
    return {"cases":cases, "scope":"NTFS_TEMPORARY_FIXTURE", "scmChanged":False, "pixInsightStarted":False,
            "r4Changed":False, "retiredReceiptPreserved":True}

if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True))