"""Include the observed ordinary preferences and hold them through witness exit."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

from avvio import FRAGMENT_SHA, PROFILE_CONTRACT_SHA
from render import PLAN_SHA, canon, need


class ProfileCustody:
    def __init__(self, path, *, ordinary, open_locks, observe):
        body = path.read_bytes()
        need(sha256(body).hexdigest() == PROFILE_CONTRACT_SHA, "DECAM_PROFILE_CONTRACT_PIN")
        self._contract = json.loads(body)
        need(self._contract["planSha256"] == PLAN_SHA and self._contract["fragmentSha256"] == FRAGMENT_SHA
             and self._contract["slot"] == 221 and self._contract["slotFileAbsent"] is True,
             "DECAM_PROFILE_CONTRACT_SCOPE")
        self._expected = dict(self._contract["ordinarySettingsObservedSha256"])
        self._ordinary = Path(ordinary)
        self._observe = observe
        self._open = open_locks
        self._locks = None

    def _guard(self):
        need(self._observe() is True and self._ordinary.resolve(strict=True) == self._ordinary
             and {p.name for p in self._ordinary.glob("*.settings")} == set(self._expected),
             "DECAM_PROFILE_ORDINARY_SCOPE")

    def acquire(self):
        self._guard()
        need(self._locks is None, "DECAM_PROFILE_ORDINARY_ALREADY_HELD")
        self._locks = self._open([
            dict(path=(self._ordinary / name).as_posix(), sha256=digest,
                 byteLength=(self._ordinary / name).stat().st_size)
            for name, digest in sorted(self._expected.items())
        ], guard=self._guard)

    def bind(self, rendered):
        result = deepcopy(rendered)
        result["launcher"]["profileContractSha256"] = PROFILE_CONTRACT_SHA
        result["mandateTarget"]["bindingSha256"] = sha256(canon(result["launcher"])).hexdigest()
        return result

    def check(self, profile, contract_pin):
        need(self._locks is not None and contract_pin == PROFILE_CONTRACT_SHA
             and profile["settingsSha256"] == self._contract["settingsSha256"]
             and profile["configuredGaiaSha256"] == self._contract["configuredGaiaSha256"]
             and profile["slot"] == self._contract["slot"]
             and profile["settings"]["spectralBinding"] == self._contract["spectralBinding"],
             "DECAM_PROFILE_LAUNCH_BINDING")
        self._locks.verify()
        return True

    def release(self, confirm_exit):
        need(self._locks is not None and confirm_exit() is True, "DECAM_PROFILE_EXIT_UNPROVEN")
        self._locks.release()
        self._locks = None

    def check_exit_integrity(self):
        need(self._locks is not None, "DECAM_PROFILE_ORDINARY_NOT_HELD")
        self._locks.verify()
        return True
