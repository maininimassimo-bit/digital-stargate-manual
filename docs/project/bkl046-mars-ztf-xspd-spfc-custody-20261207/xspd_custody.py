"""Bind the four SPFC profile exports to the existing NTFS custody."""
from hashlib import sha256
import re
from types import MappingProxyType

ORDER = (("Orion", "before"), ("Orion", "after"), ("M20", "before"), ("M20", "after"))
ROLES = {"before":"xspdBefore", "after":"xspdAfter"}
SCOPE = {"operation", "request", "reservation", "session", "subjectSha256", "descriptorSha256", "nonce"}
FAMILY = "BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


class SpectralEvidence:
    def __init__(self, *, scope, invocations, owner, live, verifier, factory, baseline, merged, fragment):
        require(set(scope) == SCOPE and scope["operation"] == FAMILY and
                type(scope["session"]) is int and scope["session"] > 0 and
                set(invocations) == {"Orion", "M20"} and len(set(invocations.values())) == 2,
                "ZTF_XSPD_SCOPE")
        require(all(type(material) is bytes for material in (factory, baseline, merged, fragment))
                and re.fullmatch(r"[a-f0-9]{64}",scope["subjectSha256"])
                and re.fullmatch(r"[a-f0-9]{64}",scope["descriptorSha256"])
                and re.fullmatch(r"[a-f0-9]{32}",scope["nonce"]), "ZTF_XSPD_INPUTS")
        self._scope = dict(scope)
        self._invocations = dict(invocations)
        self._owner, self._live, self._verifier = owner, live, verifier
        self._factory, self._baseline, self._fragment = factory, baseline, fragment
        initial = self._binding(*ORDER[0])
        require(live(initial) is True, "ZTF_XSPD_ADMISSION")
        self._prepared = MappingProxyType(verifier["after_check"](factory,baseline,merged,fragment))
        require(live(initial) is True, "ZTF_XSPD_ADMISSION")
        self._completed = []
        self._failed = False

    def _binding(self, field, phase):
        return {**self._scope,"field":field,"phase":phase,"invocation":self._invocations[field]}

    def configuration(self):
        require(not self._failed and not self._completed and
                self._live(self._binding(*ORDER[0])) is True, "ZTF_XSPD_CONFIGURATION")
        return dict(self._prepared)

    def verify_export(self, binding, *, byte_length, sha256_hex):
        require(not self._failed and len(self._completed) < len(ORDER), "ZTF_XSPD_ORDER")
        field, phase = ORDER[len(self._completed)]
        expected = self._binding(field, phase)
        require(type(binding) is dict and set(binding)==set(expected) and
                all(type(binding[k]) is type(v) and binding[k] == v for k,v in expected.items()),
                "ZTF_XSPD_BINDING")
        self._failed = True
        require(self._live(expected) is True, "ZTF_XSPD_ADMISSION")
        role = ROLES[phase]
        slot = {key:value for key,value in expected.items() if key not in
                {"phase","subjectSha256","descriptorSha256","nonce"}}
        raw = self._owner.read(slot, role, byte_length, sha256_hex)
        require(sha256(raw).hexdigest() == sha256_hex, "ZTF_XSPD_EXPORT_PIN")
        require(self._verifier["verify_effective_export"](self._factory,self._baseline,raw,
                        self._fragment,dict(self._prepared)) is True, "ZTF_XSPD_EXPORT")
        pin = self._owner.stage_pin(slot, role)
        require(pin["sha256"] == sha256_hex and pin["byteLength"] == byte_length and
                all(pin["objectId"] != previous["objectId"] for previous in self._completed),
                "ZTF_XSPD_EXPORT_IDENTITY")
        require(self._live(expected) is True, "ZTF_XSPD_ADMISSION")
        self._completed.append(dict(pin))
        self._failed = False
        return {**expected,**self._prepared,"exportPin":dict(pin)}
