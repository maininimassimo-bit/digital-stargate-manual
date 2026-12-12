"""Stage orchestration contract. There is deliberately no production SCM mutator."""
from dataclasses import dataclass
import re


SERVICE = "DSGMarsPjsrIssuer"
SID = "S-1-5-80-623455025-3015614041-2324537614-2483259741-915180139"
PIN = re.compile(r"[a-f0-9]{64}")


@dataclass(frozen=True)
class Snapshot:
    service: str
    sid: str
    state: str
    start: str
    image_config_sha256: str
    tree_manifest_sha256: str
    root_identity: str
    r4_active_sha256: str


@dataclass(frozen=True)
class Plan:
    probe_config: str
    probe_manifest: str
    bootstrap_config: str
    bootstrap_manifest: str
    probe_receipt: str
    r4_active: str
    root_identity: str


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def validate(plan):
    fields = (plan.probe_config, plan.probe_manifest, plan.bootstrap_config, plan.bootstrap_manifest,
              plan.probe_receipt, plan.r4_active)
    need(all(isinstance(value, str) and PIN.fullmatch(value) for value in fields)
         and plan.probe_config != plan.bootstrap_config and plan.probe_manifest != plan.bootstrap_manifest
         and re.fullmatch(r"[0-9]+:[0-9]+:[0-9]+", plan.root_identity), "PJSR_TRANSITION_PLAN")


def scope(row, plan):
    return (row.service == SERVICE and row.sid == SID and row.root_identity == plan.root_identity
            and row.r4_active_sha256 == plan.r4_active)


def exact(row, plan, start, config, manifest):
    return scope(row, plan) and (row.state, row.start, row.image_config_sha256, row.tree_manifest_sha256) == (
        "Stopped", start, config, manifest)


def disable_if_scoped(backend, plan):
    try:
        row = backend.observe()
    except (OSError, ValueError):
        return "UNCONFIRMED"
    if not scope(row, plan) or row.image_config_sha256 not in (plan.probe_config, plan.bootstrap_config):
        return "UNCONFIRMED"
    if row.start == "Disabled":
        return "DISABLED"
    try:
        backend.disable()
        checked = backend.observe()
    except (OSError, ValueError):
        return "UNCONFIRMED"
    return "DISABLED" if scope(checked, plan) and checked.start == "Disabled" else "UNCONFIRMED"


def transition(backend, plan):
    """Call only from an independently reviewed administrative adapter."""
    validate(plan)
    first = backend.observe()
    need(exact(first, plan, "Demand", plan.probe_config, plan.probe_manifest), "PJSR_TRANSITION_PROBE_STATE")
    need(backend.confirm_probe_receipt(plan.probe_receipt), "PJSR_TRANSITION_PROBE_RECEIPT")
    need(backend.confirm_staged_bootstrap(plan.bootstrap_manifest, plan.bootstrap_config),
         "PJSR_TRANSITION_STAGED_BOOTSTRAP")
    backend.record_intent()
    phases = []
    try:
        backend.disable()
        need(exact(backend.observe(), plan, "Disabled", plan.probe_config, plan.probe_manifest),
             "PJSR_TRANSITION_DISABLED_PROBE")
        phases.append("probeDisabled")
        backend.exchange_tree()
        need(exact(backend.observe(), plan, "Disabled", plan.probe_config, plan.bootstrap_manifest),
             "PJSR_TRANSITION_TREE")
        phases.append("treeExchanged")
        backend.point_to_bootstrap()
        need(exact(backend.observe(), plan, "Disabled", plan.bootstrap_config, plan.bootstrap_manifest),
             "PJSR_TRANSITION_CONFIG")
        need(backend.confirm_installed_bootstrap(plan.bootstrap_manifest, plan.bootstrap_config),
             "PJSR_TRANSITION_READBACK")
        phases.append("candidateVerified")
        backend.enable_demand()
        need(exact(backend.observe(), plan, "Demand", plan.bootstrap_config, plan.bootstrap_manifest),
             "PJSR_TRANSITION_DEMAND")
        phases.append("demandEnabled")
        return {"outcome": "BOOTSTRAP_DEMAND_STOPPED", "phases": phases}
    except (OSError, ValueError) as error:
        return {"outcome": disable_if_scoped(backend, plan), "phases": phases, "reason": str(error)}
