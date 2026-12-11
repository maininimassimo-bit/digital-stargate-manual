"""Stage the authenticated ZTF v9 handoff and retain its exact bytes through process exit."""
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
from subprocess import Popen
from threading import Lock
from uuid import UUID

ENTRY_SHA256 = "ac33cabfbdb7ffa43f3b256c13a090fe80b63f48a4dba73bd438afb762dd7523"
OPERATION = "BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def encode(record):
    return json.dumps(record, ensure_ascii=True, allow_nan=False, sort_keys=True,
                      separators=(",", ":")).encode("ascii")


def directory_identity(path, safe_path):
    require(safe_path(path) == path, "ZTF_HANDOFF_DIRECTORY")
    info = path.lstat()
    require(stat.S_ISDIR(info.st_mode) and info.st_ino != 0, "ZTF_HANDOFF_DIRECTORY")
    return info.st_dev, info.st_ino, info.st_birthtime_ns


def write_once(path, raw):
    with path.open("xb") as target:
        target.write(raw)
        target.flush()
        os.fsync(target.fileno())


class PreparedHandoff:
    def __init__(self, *, admitted, signed_binding, pjsr, resolve, safe_path, lock_files,
                 assert_live, verify_storage):
        require(type(pjsr) is bytes and digest(pjsr) == ENTRY_SHA256, "ZTF_HANDOFF_ENTRY_BYTES")
        reservation = admitted["reservation"]
        require(admitted["operation"] == OPERATION and str(UUID(reservation)) == reservation,
                "ZTF_HANDOFF_OPERATION")
        signed_raw = encode(signed_binding)
        require(signed_binding["reservation"] == reservation and signed_binding["entrySha256"] == ENTRY_SHA256,
                "ZTF_HANDOFF_SCOPE")
        directory = Path(signed_binding["workRoot"])
        require(directory.drive == "O:" and directory.name == reservation and
                directory.as_posix() == signed_binding["workRoot"], "ZTF_HANDOFF_DIRECTORY")
        original = directory_identity(directory, safe_path)

        def guard():
            require(assert_live() is True, "ZTF_HANDOFF_ADMISSION_LOST")
            require(directory_identity(directory, safe_path) == original and
                    verify_storage(directory, original) is True, "ZTF_HANDOFF_STORAGE_DRIFT")

        guard()
        plan = resolve(signed_binding)
        require(encode(signed_binding) == signed_raw and
                plan["signedBindingSha256"] == digest(signed_raw) and
                plan["scope"]["reservation"] == reservation and
                plan["scope"]["operation"] == OPERATION and
                plan["scope"]["session"] == admitted["session"], "ZTF_HANDOFF_PLAN_SCOPE")
        plan_raw = encode(plan)
        items = {"candidata-pjsr.js": pjsr, "piano-firmato.json": signed_raw, "piano-risolto.json": plan_raw}
        guard()
        require(all(not os.path.lexists(directory/name) for name in items), "ZTF_HANDOFF_EXISTING")
        pins = []
        for name, raw in items.items():
            guard()
            target = directory / name
            write_once(target, raw)
            pins.append(dict(path=target.as_posix(), sha256=digest(raw), byteLength=len(raw)))
        self._guard = guard
        self._files = lock_files(pins, guard=guard)
        self._lifecycle = Lock()
        self._startup=None
        self._startup_pin=None
        self._state = "READY"
        self._original = None
        self.directory = directory
        self.signed_binding_sha256 = digest(signed_raw)
        self.resolved_plan_sha256 = digest(plan_raw)

    def handoff_receipt(self):
        require(self._state == "READY", "ZTF_HANDOFF_LAUNCH_ORDER")
        self._guard()
        self._files.verify()
        return dict(entrySha256=ENTRY_SHA256, bindingSha256=self.signed_binding_sha256,
                    resolvedPlanSha256=self.resolved_plan_sha256, root=self.directory.as_posix())

    def stage_startup(self, raw, expected, lock_files):
        with self._lifecycle:
            require(self._state=="READY" and self._startup is None,"ZTF_SCRIPT_CUSTODY_ORDER")
            require(type(raw) is bytes and 0<len(raw)<=512*1024 and digest(raw)==expected,
                    "ZTF_SCRIPT_CUSTODY_PIN")
            self._guard()
            path=self.directory/"avvio-native.js"
            write_once(path,raw)
            self._startup=lock_files([dict(path=path.as_posix(),sha256=expected,byteLength=len(raw))],guard=self._guard)
            self._startup_pin=expected

    def verify_before_launch(self):
        receipt=self.handoff_receipt()
        require(self._startup is not None,"ZTF_SCRIPT_CUSTODY_REQUIRED")
        self._startup.verify()
        return {**receipt,"startupScriptSha256":self._startup_pin}

    def create_original(self, authorize_launch, spawn_original, *, preflight):
        with self._lifecycle:
            pins = self.verify_before_launch()
            require(authorize_launch(pins.copy()) is True, "ZTF_HANDOFF_PERMIT")
            self.verify_before_launch()
            preflight()
            # If the launcher raises after creating the process, the files stay held.
            self._state = "STARTING"
        original = spawn_original(self.directory)
        require(isinstance(original, Popen), "ZTF_HANDOFF_PROCESS_HANDLE")
        with self._lifecycle:
            self._original = original
            self._state = "BOUND"
        return original

    def abandon_before_launch(self):
        with self._lifecycle:
            require(self._state == "READY", "ZTF_HANDOFF_ABANDON_ORDER")
            if self._startup is not None:
                self._startup.release()
            self._files.release()
            self._state = "CLOSED"

    def verify_original(self, original):
        with self._lifecycle:
            require(self._state=="BOUND" and original is self._original and original.poll() is None,
                    "ZTF_HANDOFF_PROCESS_HANDLE")
            self._guard()
            self._files.verify()
            self._startup.verify()
            return dict(entrySha256=ENTRY_SHA256,bindingSha256=self.signed_binding_sha256,
                        resolvedPlanSha256=self.resolved_plan_sha256,root=self.directory.as_posix())

    def release_after_exit(self, original):
        with self._lifecycle:
            require(self._state == "BOUND" and original is self._original and original.poll() is not None,
                    "ZTF_HANDOFF_ORIGINAL_EXIT_UNPROVEN")
            self._startup.release()
            self._files.release()
            self._state = "CLOSED"
