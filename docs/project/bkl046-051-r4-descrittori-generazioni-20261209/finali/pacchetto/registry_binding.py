"""Decode an administrator-provisioned NTFS identity binding. Observation never provisions one."""
from contextlib import contextmanager, ExitStack
from hashlib import sha256
from pathlib import Path
import json
import re
import winreg


SCHEMA = "DSG_R4_REGISTRY_IDENTITY_V1"
REGISTRY_KEY = r"SOFTWARE\DigitalStarGate\PixInsight\R4"
REGISTRY_VALUE = "RegistryIdentity"
PREDECESSOR = Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state")
CANONICAL = PREDECESSOR.with_name("state-v2")
SELECTOR = CANONICAL.parent / "GENERATION.json"
GENERATION_SCHEMA = "DSG_R4_GENERATION_IDENTITY_V1"


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def distinct(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, "R4_REGISTRY_BINDING_DUPLICATE")
        result[key] = value
    return result


def decode_identity(value):
    need(type(value) is list and len(value) == 2, "R4_REGISTRY_BINDING_ID_FIELDS")
    volume, file_id = value
    need(type(volume) is str and re.fullmatch(r"[1-9][0-9]{0,19}", volume)
         and int(volume) <= (1 << 64) - 1, "R4_REGISTRY_BINDING_VOLUME")
    need(type(file_id) is str and re.fullmatch(r"[a-f0-9]{32}", file_id)
         and int(file_id, 16) != 0, "R4_REGISTRY_BINDING_FILE_ID")
    return int(volume), bytes.fromhex(file_id)


def decode(raw, state, expected_current):
    need(type(raw) is str and 0 < len(raw) <= 8192, "R4_REGISTRY_BINDING_LENGTH")
    doc = json.loads(raw, object_pairs_hook=distinct)
    need(type(doc) is dict and set(doc) == {"protocol", "statePath", "stateChain", "lock", "currentSha256"}
         and doc["protocol"] == SCHEMA, "R4_REGISTRY_BINDING_SCHEMA")
    need(type(expected_current) is str and re.fullmatch(r"[a-f0-9]{64}", expected_current)
         and doc["currentSha256"] == expected_current, "R4_REGISTRY_BINDING_CURRENT")
    need(doc["statePath"] == str(state) and state.is_absolute(), "R4_REGISTRY_BINDING_PATH")
    parts = doc["stateChain"]
    need(type(parts) is list and len(parts) == len(state.parents) + 1, "R4_REGISTRY_BINDING_ANCESTORS")
    chain = tuple(map(decode_identity, parts))
    lock_id = decode_identity(doc["lock"])
    need(len(set((*chain, lock_id))) == len(chain) + 1
         and all(part[0] == lock_id[0] for part in chain), "R4_REGISTRY_BINDING_SCOPE")
    return chain, lock_id


def verify_observer(current, chain, lock_id):
    document = json.loads(current, object_pairs_hook=distinct)
    observer = document.get("archiveObserver") if type(document) is dict else None
    need(type(observer) is dict and set(observer) == {"protocol", "stateIds", "lockId", "archiveId"}
         and observer["protocol"] == "DSG_R4_ARCHIVE_OBSERVER_V1", "R4_REGISTRY_OBSERVER_REQUIRED")
    state_ids = observer["stateIds"]
    need(type(state_ids) is list and len(state_ids) == len(chain)
         and tuple(map(decode_identity, state_ids)) == chain, "R4_REGISTRY_OBSERVER_STATE")
    need(decode_identity(observer["lockId"]) == lock_id, "R4_REGISTRY_OBSERVER_LOCK")
    decode_identity(observer["archiveId"])


def scope_from_binding(raw, state, expected_current, windows, bound_state):
    chain, lock_id = decode(raw, state, expected_current)
    api = windows["WindowsFiles"]()

    @contextmanager
    def pin(actual_path):
        need(Path(actual_path) == state, "R4_REGISTRY_BINDING_PATH")
        with bound_state(state, chain, lock_id, api, windows) as verify_lock:
            with api.reader(state.parent / "CURRENT.json") as (handle, stream):
                meta, current = api.snapshot(handle, stream)
                need(meta[0][0] == lock_id[0], "R4_REGISTRY_CURRENT_VOLUME")
                need(sha256(current).hexdigest() == expected_current, "R4_REGISTRY_CURRENT_CHANGED")
                verify_observer(current, chain, lock_id)
                yield verify_lock

    return pin


def generation_scope(raw, state, predecessor, selector, expected_current, windows, bound_state):
    need(type(raw) is str and 0 < len(raw) <= 16384, "R4_GENERATION_POLICY_LENGTH")
    doc = json.loads(raw, object_pairs_hook=distinct)
    need(type(doc) is dict and set(doc) == {"protocol", "next", "previousChain", "previousLock",
                                          "selectorId", "selectorSha256"}
         and doc["protocol"] == GENERATION_SCHEMA, "R4_GENERATION_POLICY_SCHEMA")
    next_raw = json.dumps(doc["next"], separators=(",", ":"))
    next_chain, next_lock = decode(next_raw, state, expected_current)
    parts = doc["previousChain"]
    need(type(parts) is list and len(parts) == len(predecessor.parents) + 1,
         "R4_GENERATION_PREVIOUS_CHAIN")
    previous_chain = tuple(map(decode_identity, parts))
    previous_lock = decode_identity(doc["previousLock"])
    selector_id = decode_identity(doc["selectorId"])
    digest = doc["selectorSha256"]
    need(type(digest) is str and re.fullmatch(r"[a-f0-9]{64}", digest), "R4_GENERATION_SELECTOR_DIGEST")
    need(state.parent == predecessor.parent == selector.parent and state != predecessor
         and next_chain[:-1] == previous_chain[:-1]
         and len({*next_chain, previous_chain[-1], next_lock, previous_lock, selector_id}) == len(next_chain) + 4
         and all(part[0] == next_lock[0] for part in (*previous_chain, previous_lock, selector_id)),
         "R4_GENERATION_IDENTITY_SCOPE")
    next_scope = scope_from_binding(next_raw, state, expected_current, windows, bound_state)
    api = windows["WindowsFiles"]()

    @contextmanager
    def pin(actual_path):
        need(Path(actual_path) == state, "R4_REGISTRY_BINDING_PATH")
        with bound_state(predecessor, previous_chain, previous_lock, api, windows) as verify_previous:
            with api.reader(selector) as (selector_handle, stream):
                meta, content = api.snapshot(selector_handle, stream)
                need(meta[0] == selector_id and sha256(content).hexdigest() == digest,
                     "R4_GENERATION_SELECTOR_CHANGED")
                marker = json.loads(content, object_pairs_hook=distinct)
                need(type(marker) is dict and set(marker) == {"old", "new"}
                     and decode_identity(marker["old"]) == previous_lock
                     and decode_identity(marker["new"]) == next_lock, "R4_GENERATION_SELECTOR_BINDING")
                with api.reader(predecessor / "host.lock") as (old_handle, _):
                    def check_previous():
                        verify_previous(old_handle)
                        need(api.info(old_handle, 0, windows["BasicInfo"]).attributes & 1,
                             "R4_GENERATION_PREVIOUS_NOT_SEALED")
                        try:
                            (predecessor / "active.json").lstat()
                        except FileNotFoundError:
                            return
                        raise ValueError("R4_GENERATION_PREVIOUS_RESERVATION_PRESENT")

                    check_previous()
                    with next_scope(state) as verify_next:
                        def verify_lock(handle):
                            verify_next(handle)
                            check_previous()

                        yield verify_lock

    return pin


def local_machine_binding(expected_current, windows, bound_state):
    access = winreg.KEY_QUERY_VALUE | winreg.KEY_WOW64_64KEY
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, REGISTRY_KEY, 0, access) as key:
        raw, value_type = winreg.QueryValueEx(key, REGISTRY_VALUE)
    need(value_type == winreg.REG_SZ, "R4_REGISTRY_BINDING_REGISTRY_TYPE")
    return generation_scope(raw, CANONICAL, PREDECESSOR, SELECTOR, expected_current, windows, bound_state)


def identity_fields(api, state, types):
    """Observe existing handles using FILE_READ_ATTRIBUTES only."""
    with ExitStack() as held:
        chain = tuple(api.identity(held.enter_context(api.directory(path)))
                      for path in (*reversed(state.parents), state))
        handle = api.open(state / "host.lock", 0x80, 7, 0)
        try:
            basic = api.info(handle, 0, types["BasicInfo"])
            standard = api.info(handle, 1, types["StandardInfo"])
            need(not standard.directory and not standard.delete_pending and standard.links == 1
                 and not basic.attributes & 0x400, "R4_REGISTRY_LOCK_KIND")
            lock_id = api.identity(handle)
        finally:
            need(api.close_handle(handle), "R4_REGISTRY_OBSERVATION_CLOSE")
    return chain, lock_id

