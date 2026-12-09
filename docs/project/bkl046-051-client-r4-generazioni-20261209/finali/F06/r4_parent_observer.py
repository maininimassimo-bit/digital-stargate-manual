"""Read-only R4 reservation observer for the original BKL-051 F06 parent."""
from contextlib import ExitStack
from hashlib import sha256
import json
import os
import re
import winreg

from .collect_guardian_binding import ROOT, ProcessObservers, coordinator_module, read_records, read_stable
from .guardian_binding import record, require, unique


OPERATION = "05664aa9514d4debb235d72284e00693"
REGISTRY_KEY = r"SOFTWARE\DigitalStarGate\PixInsight\R4"
HEX = re.compile(r"[a-f0-9]{64}")


def _observe(state, toolhelp, *, reservation, guardian_pid, active_sha256, original_sha256):
    require(type(guardian_pid) is int and 0 < guardian_pid < 2**32, "F06_R4_GUARDIAN_PID")
    require(type(reservation) is str and re.fullmatch(
        r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}", reservation),
        "F06_R4_RESERVATION_FORMAT")
    parent_pid, operator_pid = os.getpid(), os.getppid()
    require(len({parent_pid, guardian_pid, operator_pid}) == 3, "F06_R4_PROCESS_ROLES")
    observations = ProcessObservers(toolhelp)
    with ExitStack() as stack:
        handles = {pid: stack.enter_context(observations.open(pid))
                   for pid in (parent_pid, guardian_pid, operator_pid)}
        before = observations.sample(handles)
        active, acquired, original = before_records = read_records(state, guardian_pid)
        require(before_records == read_records(state, guardian_pid), "F06_R4_RECORD_DRIFT")
        require(before == observations.sample(handles), "F06_R4_PROCESS_DRIFT")
    owner = record(active[0], {"protocol", "milestone", "operation", "reservation",
                               "coordinatorPid", "startedUTC"})
    require(active[0] == acquired[0] and owner["protocol"] == "DSG_PI_SERIAL_V1"
            and owner["milestone"] == "BKL-051" and owner["operation"] == OPERATION
            and owner["reservation"] == reservation and sha256(active[0]).hexdigest() == active_sha256,
            "F06_R4_ACTIVE_SCOPE")
    parent, guardian, operator = (before[pid] for pid in (parent_pid, guardian_pid, operator_pid))
    birth = parent["creationFiletime"]
    require(parent["parentPid"] == guardian["parentPid"] == operator_pid and
            operator["creationFiletime"] <= guardian["creationFiletime"] <= birth,
            "F06_R4_PARENT_LINEAGE")
    recorded = record(original[0], {"pid", "creationFiletime", "callerPid"})
    require(all(type(value) is int for value in recorded.values()) and
            recorded == dict(pid=parent_pid, creationFiletime=birth, callerPid=operator_pid) and
            sha256(original[0]).hexdigest() == original_sha256, "F06_R4_ORIGINAL_IDENTITY")
    return dict(operation=OPERATION, reservation=reservation, parentPid=parent_pid,
                parentCreationFiletime=str(birth), guardianPid=guardian_pid,
                guardianCreationFiletime=str(guardian["creationFiletime"]),
                operatorPid=operator_pid, activeSha256=active_sha256, originalSha256=original_sha256)


def read_registry_policy():
    access = winreg.KEY_QUERY_VALUE | winreg.KEY_WOW64_64KEY
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, REGISTRY_KEY, 0, access) as key:
        raw, value_type = winreg.QueryValueEx(key, "RegistryIdentity")
    require(value_type == winreg.REG_SZ, "F06_R4_MACHINE_POLICY_TYPE")
    return raw


def verify_installation(root, raw):
    require(type(raw) is str and 0 < len(raw) <= 16384, "F06_R4_MACHINE_POLICY_BYTES")
    generation = json.loads(raw, object_pairs_hook=unique)
    require(type(generation) is dict and generation.get("protocol") == "DSG_R4_GENERATION_IDENTITY_V1",
            "F06_R4_GENERATION_POLICY_REQUIRED")
    policy = generation.get("next")
    require(type(policy) is dict and set(policy) == {"protocol", "statePath", "stateChain", "lock", "currentSha256"}
            and policy["protocol"] == "DSG_R4_REGISTRY_IDENTITY_V1"
            and policy["statePath"] == str(root / "state-v2")
            and type(policy["currentSha256"]) is str and HEX.fullmatch(policy["currentSha256"]),
            "F06_R4_MACHINE_POLICY_SCOPE")
    digest = policy["currentSha256"]
    current_raw, _ = read_stable(root / "CURRENT.json", limit=65536)
    require(sha256(current_raw).hexdigest() == digest, "F06_R4_INSTALLED_PIN:CURRENT.json")
    current = json.loads(current_raw, object_pairs_hook=unique)
    require(type(current) is dict and current.get("protocol") == "DSG_PI_COMMON_COORDINATION_R4"
            and current.get("identityProtocol") == "DSG_PARENT_IDENTITY_FD3_V2"
            and current.get("state") == "COMMON_POLICY_REQUIRES_QUALIFIED_BINDINGS"
            and current.get("root") == str(root) and current.get("sharedState") == str(root / "state-v2")
            and current.get("manifest") == str(root / "MANIFEST-R4.json")
            and current.get("participants") == ["BKL-046", "BKL-049", "BKL-051"]
            and current.get("newScientificPlanBindingRequired") is True
            and current.get("processAdoptionAllowed") is False
            and current.get("recoveryOrAutomaticRetryProvided") is False,
            "F06_R4_CURRENT_SCOPE")
    observer = current.get("archiveObserver")
    require(type(observer) is dict and observer.get("protocol") == "DSG_R4_ARCHIVE_OBSERVER_V1"
            and type(policy["stateChain"]) is list and len(policy["stateChain"]) == len(root.parents) + 2
            and observer.get("stateIds") == policy["stateChain"] and observer.get("lockId") == policy["lock"],
            "F06_R4_CURRENT_OBSERVER")
    manifest_pin, coordinator_pin = current.get("manifestSha256"),current.get("reviewedGuardianSha256")
    require(all(type(value) is str and HEX.fullmatch(value) for value in (manifest_pin,coordinator_pin)),
            "F06_R4_CURRENT_HASHES")
    manifest_raw, _ = read_stable(root / "MANIFEST-R4.json", limit=65536)
    require(sha256(manifest_raw).hexdigest() == manifest_pin, "F06_R4_INSTALLED_PIN:MANIFEST-R4.json")
    rows = json.loads(manifest_raw, object_pairs_hook=unique)
    require(type(rows) is list and len(rows) == 2 and
            sum(type(row) is dict and row.get("Path") == str(root / "coordinator.py")
                and row.get("Hash","").lower() == coordinator_pin for row in rows) == 1,
            "F06_R4_MANIFEST_COORDINATOR")
    return digest, coordinator_pin


def make_read_live(*, reservation, guardian_pid, active_sha256, original_sha256):
    raw = read_registry_policy()
    current_sha, coordinator_sha = verify_installation(ROOT, raw)
    module = coordinator_module(coordinator_sha)
    policy = module.pinned_registry_module("registry_binding.py")
    identity = module.pinned_registry_module("identita.py")
    state = ROOT / "state-v2"
    scope = policy["generation_scope"](raw, state, ROOT / "state", ROOT / "GENERATION.json",
                                       current_sha, vars(module), identity["bound_state"])
    api = module.WindowsFiles()

    def read_live():
        require(read_registry_policy() == raw, "F06_R4_INSTALLATION_CHANGED")
        require(verify_installation(ROOT, raw) == (current_sha, coordinator_sha),
                "F06_R4_INSTALLATION_CHANGED")
        with scope(state) as verify:
            handle = api.open(state / "host.lock", 0x80, 7, 0)
            try:
                verify(handle)
                result = _observe(state, module.toolhelp, reservation=reservation, guardian_pid=guardian_pid,
                                  active_sha256=active_sha256, original_sha256=original_sha256)
                verify(handle)
                require(read_registry_policy() == raw, "F06_R4_INSTALLATION_CHANGED")
                return result
            finally:
                require(api.close_handle(handle), "F06_R4_LOCK_METADATA_CLOSE")

    return read_live
