"""Exercise the integration with v424, v425 validation and real v430 renames."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import tempfile
from types import ModuleType, SimpleNamespace

from orchestratore import Backend


ROOT = Path(__file__).parent.parent
ACTIVE = "8928901db1f608b24d46a610f5707625073d586c0977b2129ccfc5321fe64a5a"
R4 = Path(r"K:\DigitalStarGate\pixinsight-coordination-20261114-r1\state\active.json")
ATTEMPT = "43200000000000000000000000000000"


def pinned(name, relative, pin):
    path = ROOT / relative
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == pin
    module = ModuleType(name)
    sys.modules[name] = module
    exec(compile(raw, str(path), "exec"), module.__dict__)
    return module.__dict__


def run_case(parent, case, transition, scm, tree):
    plan = transition["Plan"](scm["PROBE"], "a"*64, "b"*64, "c"*64, "d"*64, ACTIVE, "1:2:3")
    name = tree["CONTROL"]
    old = parent / name
    stage = parent / f"{name}.stage-{ATTEMPT}"
    old.mkdir()
    stage.mkdir()
    (old / "probe-result").write_bytes(b"fixture probe")
    (stage / "payload").write_bytes(b"fixture bootstrap")
    restrictions = dict(ServiceSidType=3, RequiredPrivileges=["SeChangeNotifyPrivilege"])
    row = dict(servicePresent=True, command=scm["command"](plan.probe_config), account=scm["ACCOUNT"],
               serviceType=16, errorControl=1, start=3, state=1, pid=0, winError=0, serviceError=0)
    events = []
    intent = parent / "intent"

    def action(kind, config, **kwargs):
        change = scm["prepare_change"](row, restrictions, kind, config, **kwargs)
        events.append(kind)
        if change["start"] != scm["NO_CHANGE"]:
            row["start"] = change["start"]
        if change["command"]:
            row["command"] = change["command"]

    def publish_intent():
        with intent.open("xb") as file:
            body = b"fixture administrative intent"
            file.write(body)
            file.flush()
            os.fsync(file.fileno())
        return sha256(body).hexdigest()

    def verify_payload(path, manifest, config):
        expected = b"fixture bootstrap"
        if path == old and case == "installed_readback_failed":
            expected = b"wrong bytes"
        assert path in (stage, old)
        if (path / "payload").read_bytes() != expected:
            raise ValueError("fixture payload changed")
        return {"filesVerified": 804, "securityDescriptorsVerified": 866, "manifestSha256": manifest, "configurationSha256": config,
                "payloadIdentity": ":".join(map(str, tree["identity"](path)))}

    def retained():
        if case == "r4_drift_before_demand" and "point" in events:
            return "0"*64
        return sha256(R4.read_bytes()).hexdigest()

    custody = SimpleNamespace(
        root_identity=lambda: plan.root_identity,
        prove_retained_r4=retained,
        probe_receipt_pin=lambda: "0"*64 if case == "receipt_mismatch" else plan.probe_receipt,
        publish_intent=publish_intent,
        read_intent=lambda: sha256(intent.read_bytes()).hexdigest(),
    )
    simulation = dict(scm, inspect=lambda: row.copy(), privileges=lambda: restrictions, apply=action)
    backend = Backend(plan, transition=transition, scm=simulation, tree=tree, installation=verify_payload,
                      custody=custody, parent=parent, attempt=ATTEMPT)
    try:
        outcome = transition["transition"](backend, plan)["outcome"]
    except ValueError as error:
        assert case == "receipt_mismatch" and str(error) == "PJSR_TRANSITION_PROBE_RECEIPT"
        outcome = "REFUSED_BEFORE_MUTATION"
    expected = {
        "success": ("BOOTSTRAP_DEMAND_STOPPED", ["disable", "point", "enable"], 3),
        "receipt_mismatch": ("REFUSED_BEFORE_MUTATION", [], 3),
        "installed_readback_failed": ("DISABLED", ["disable", "point"], 4),
        "r4_drift_before_demand": ("UNCONFIRMED", ["disable", "point"], 4),
    }[case]
    assert (outcome, events, row["start"]) == expected
    original = parent / f"{name}.probe-{ATTEMPT}" if events else old
    assert (original / "probe-result").read_bytes() == b"fixture probe"
    return dict(case=case, outcome=outcome, mutations=events, serviceStart=row["start"])


def run():
    transition = pinned("transition", "BKL046-MARS-PJSR-SCM-transizione-v424/transizione.py",
                        "d86b8920c43b06ace7d97c821566b1b703ca7a7a01ad986975854837a605f231")
    scm = pinned("scm", "BKL046-MARS-PJSR-SCM-adattatore-v425/scm_limitato.py",
                 "1606bc634d7502e8543e5a81fae3d4bffa5b5fadef9bd540c1bef193d66f16c4")
    tree = pinned("tree", "BKL046-MARS-PJSR-SCM-scambio-albero-v430/scambia.py",
                  "bd3a900c2f71d1e171dcd312c8562b12a005ab09deef0a4240b1b6e5969bfe62")
    assert scm["inspect"]() == {"servicePresent": False}
    cases = []
    for case in ("success", "receipt_mismatch", "installed_readback_failed", "r4_drift_before_demand"):
        with tempfile.TemporaryDirectory(prefix="prove-", dir=Path(__file__).parent) as lab:
            cases.append(run_case(Path(lab).resolve(), case, transition, scm, tree))
    assert sha256(R4.read_bytes()).hexdigest() == ACTIVE
    print(json.dumps(dict(host=os.environ["COMPUTERNAME"], cases=cases, scmMutationsSimulated=True,
                          windowsProbeServicePresent=False, canonicalActiveSha256=ACTIVE),
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    run()

