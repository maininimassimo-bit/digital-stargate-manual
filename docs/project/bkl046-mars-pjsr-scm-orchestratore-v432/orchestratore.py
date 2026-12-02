"""Compose the reviewed-scope checks before changing a single SCM registration.

The administrative caller supplies handle-based ACL readback, evidence and its
exclusive context. This module has no command-line mutation entry point.
"""
from pathlib import Path
import re


ATTEMPT = re.compile(r"[0-9a-f]{32}")


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


class Backend:
    def __init__(self, plan, *, transition, scm, tree, installation, custody, parent, attempt):
        need(ATTEMPT.fullmatch(attempt), "PJSR_COMPOSE_ATTEMPT")
        self.plan = plan
        self.transition, self.scm, self.tree = transition, scm, tree
        self.installation, self.custody = installation, custody
        self.parent, self.attempt = Path(parent), attempt
        name = self.tree["CONTROL"]
        self.control = self.parent / name
        self.stage = self.parent / f"{name}.stage-{attempt}"
        self.parent_id = self.tree["identity"](self.parent)
        self.original_id = self.tree["identity"](self.control)
        self.candidate_id = self.tree["identity"](self.stage)
        self.intent = None

    def observe(self):
        plan = self.plan
        root = self.custody.root_identity()
        need(root == plan.root_identity, "PJSR_COMPOSE_ADMIN_ROOT")
        active = self.custody.prove_retained_r4()
        row = self.scm["inspect"]()
        need(row.get("servicePresent") is True, "PJSR_COMPOSE_SERVICE_MISSING")
        command = self.scm["command"]
        pins = {command(pin): pin for pin in (plan.probe_config, plan.bootstrap_config)}
        need(row["command"] in pins and row["start"] in (3, 4), "PJSR_COMPOSE_SCM_CONFIGURATION")
        pin = pins[row["command"]]
        start = "Demand" if row["start"] == 3 else "Disabled"
        state = "Stopped" if row["state"] == 1 and row["pid"] == row["winError"] == row["serviceError"] == 0 else "Other"
        self.scm["prepare_change"](row, self.scm["privileges"](), "disable", plan.bootstrap_config)
        manifest = "0"*64
        if not self.tree["absent"](self.control):
            current = self.tree["identity"](self.control)
            manifest = {self.original_id: plan.probe_manifest,
                        self.candidate_id: plan.bootstrap_manifest}.get(current, manifest)
        return self.transition["Snapshot"](self.transition["SERVICE"], self.transition["SID"], state,
                                           start, pin, manifest, root, active)

    def verify_intent(self):
        need(self.intent is not None and self.custody.read_intent() == self.intent,
             "PJSR_COMPOSE_INTENT_DRIFT")

    def confirm_probe_receipt(self, pin):
        return self.custody.probe_receipt_pin() == pin

    def confirm_staged_bootstrap(self, manifest, config):
        return self.check_tree(self.stage, manifest, config)

    def confirm_installed_bootstrap(self, manifest, config):
        return self.check_tree(self.control, manifest, config)

    def check_tree(self, path, manifest, config):
        result = self.installation(path, manifest, config)
        expected = ":".join(map(str, self.candidate_id))
        return (result["payloadIdentity"] == expected and result["manifestSha256"] == manifest
                and result["configurationSha256"] == config and result["filesVerified"] == 804
                and result["securityDescriptorsVerified"] == 866)

    def record_intent(self):
        self.intent = self.custody.publish_intent()
        self.verify_intent()

    def disabled_probe(self):
        self.require_phase(self.plan.probe_config, "Disabled")

    def require_phase(self, config, start):
        row = self.observe()
        need(row.state == "Stopped" and row.start == start and row.image_config_sha256 == config
             and row.r4_active_sha256 == self.plan.r4_active, "PJSR_COMPOSE_PHASE_DRIFT")

    def disable(self):
        self.verify_intent()
        self.scm["apply"]("disable", self.plan.bootstrap_config)

    def exchange_tree(self):
        self.tree["exchange_tree"](self.parent, self.attempt, parent_id=self.parent_id,
                                   original_id=self.original_id, candidate_id=self.candidate_id,
                                   require_disabled=self.disabled_probe, verify_intent=self.verify_intent)

    def point_to_bootstrap(self):
        self.verify_intent()
        self.disabled_probe()
        self.scm["apply"]("point", self.plan.bootstrap_config)

    def enable_demand(self):
        self.verify_intent()
        self.require_phase(self.plan.bootstrap_config, "Disabled")
        need(self.confirm_installed_bootstrap(self.plan.bootstrap_manifest, self.plan.bootstrap_config),
             "PJSR_COMPOSE_FINAL_READBACK")
        self.require_phase(self.plan.bootstrap_config, "Disabled")
        self.verify_intent()
        self.scm["apply"]("enable", self.plan.bootstrap_config, qualifies_installed=True)

