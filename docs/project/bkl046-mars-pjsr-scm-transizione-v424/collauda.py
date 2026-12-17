from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile


HERE = Path(__file__).parent
PIN = "d86b8920c43b06ace7d97c821566b1b703ca7a7a01ad986975854837a605f231"
ACTIVE = "8928901db1f608b24d46a610f5707625073d586c0977b2129ccfc5321fe64a5a"
STATE = Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/active.json")


def digest(raw):
    return sha256(raw).hexdigest()


def durable_create(path, data):
    import os
    with path.open("xb") as file:
        file.write(data)
        file.flush()
        os.fsync(file.fileno())


def main(destination):
    code = HERE/"transizione.py"
    assert digest(code.read_bytes()) == PIN and digest(STATE.read_bytes()) == ACTIVE
    lib = runpy.run_path(str(code))
    execute, plan_type, snapshot = (lib[key] for key in ("transition", "Plan", "Snapshot"))
    probe_bytes = b'fixture old tree'
    candidate_bytes = b'fixture reviewed replacement tree'
    plan = plan_type("f87a5b23f8aaf05be366a4af2eab229f7e615b52f13e761a25a761a16c837fd1",
                     digest(probe_bytes), "b"*64, digest(candidate_bytes), "a"*64, ACTIVE, "1:2:3")

    class Fixture:
        def __init__(self, base, fault):
            self.base, self.fault = base, fault
            self.config, self.start, self.state = plan.probe_config, "Demand", "Stopped"
            self.control = base/"service-tree"
            self.stage = base/"staged-bootstrap"
            self.retired = base/"retired-probe"
            self.mutations = []
            for folder, raw in ((self.control, probe_bytes), (self.stage, candidate_bytes)):
                folder.mkdir()
                durable_create(folder/"manifest", raw)

        def observe(self):
            current = self.control/"manifest"
            return snapshot(lib["SERVICE"], lib["SID"], self.state, self.start, self.config,
                            digest(current.read_bytes()) if current.is_file() else "0"*64,
                            plan.root_identity, ACTIVE)

        def confirm_probe_receipt(self, pin):
            return pin == plan.probe_receipt and self.fault != "wrongProbeReceipt"

        def confirm_staged_bootstrap(self, manifest, config):
            return (digest((self.stage/"manifest").read_bytes()) == manifest and config == plan.bootstrap_config
                    and self.fault != "invalidStage")

        def confirm_installed_bootstrap(self, manifest, config):
            return (digest((self.control/"manifest").read_bytes()) == manifest and self.config == config
                    and self.fault != "installedAclMismatch")

        def record_intent(self):
            durable_create(self.base/"intent", b"fixture administrative intent")

        def disable(self):
            self.mutations.append("disable")
            self.start = "Disabled"
            if self.fault == "lostDisableResponse":
                raise OSError("fixture reply lost")
            if self.fault == "racedServiceStart":
                self.state = "Running"

        def exchange_tree(self):
            assert self.start == "Disabled"
            self.mutations.append("exchangeTree")
            self.control.rename(self.retired)
            if self.fault == "betweenTreeRenames":
                raise OSError("fixture interrupted tree exchange")
            self.stage.rename(self.control)

        def point_to_bootstrap(self):
            assert self.start == "Disabled"
            self.mutations.append("repoint")
            self.config = plan.bootstrap_config
            if self.fault == "lostRepointResponse":
                raise OSError("fixture reply lost")
            if self.fault == "unrecognizedConfiguration":
                self.config = "c"*64

        def enable_demand(self):
            assert self.config == plan.bootstrap_config and self.start == "Disabled"
            self.mutations.append("enableDemand")
            self.start = "Demand"
            if self.fault == "lostDemandResponse":
                raise OSError("fixture reply lost")

    cases = []
    for fault, expected in (
        ("success", "BOOTSTRAP_DEMAND_STOPPED"),
        ("wrongProbeReceipt", "REFUSED_BEFORE_MUTATION"),
        ("invalidStage", "REFUSED_BEFORE_MUTATION"),
        ("lostDisableResponse", "DISABLED"),
        ("racedServiceStart", "DISABLED"),
        ("betweenTreeRenames", "DISABLED"),
        ("lostRepointResponse", "DISABLED"),
        ("installedAclMismatch", "DISABLED"),
        ("lostDemandResponse", "DISABLED"),
        ("unrecognizedConfiguration", "UNCONFIRMED"),
    ):
        with tempfile.TemporaryDirectory(prefix="scm-transition-fixture-", dir=HERE) as name:
            fixture = Fixture(Path(name), fault)
            try:
                result = execute(fixture, plan)
                outcome = result["outcome"]
            except ValueError as exc:
                assert str(exc) in ("PJSR_TRANSITION_PROBE_RECEIPT", "PJSR_TRANSITION_STAGED_BOOTSTRAP")
                outcome = "REFUSED_BEFORE_MUTATION"
            assert outcome == expected
            if outcome == "REFUSED_BEFORE_MUTATION":
                assert not fixture.mutations and not (fixture.base/"intent").exists()
            if "exchangeTree" in fixture.mutations:
                assert fixture.mutations[0] == "disable"
                assert (fixture.retired/"manifest").read_bytes() == probe_bytes
            if outcome == "DISABLED":
                assert fixture.start == "Disabled"
            if fault == "racedServiceStart":
                assert fixture.state == "Running" and fixture.mutations == ["disable"]
            if fault == "lostDemandResponse":
                assert fixture.mutations[-1] == "disable"
            if fault == "unrecognizedConfiguration":
                assert fixture.mutations == ["disable", "exchangeTree", "repoint"]
            cases.append({"scenario": fault, "outcome": outcome, "mutations": fixture.mutations})
    assert digest(STATE.read_bytes()) == ACTIVE
    report = {"schema": "BKL046_MARS_PJSR_TRANSITION_FIXTURE_V1",
              "actualNtfsTreeExchange": True, "scmMutatorSimulated": True,
              "originalProbeTreePreserved": True, "cases": cases,
              "productionServiceChanged": False, "admitted": False, "pixInsightStarted": False}
    with Path(destination).open("x", encoding="utf-8", newline="\n") as file:
        json.dump(report, file, sort_keys=True, indent=2)
        file.write("\n")


if __name__ == "__main__":
    main(sys.argv[1])
