"""Require an independently held XSPD export for each SPFC spectral check."""
from threading import Lock

ORDER=(("Orion","before"),("Orion","after"),("M20","before"),("M20","after"))
ROLES={"before":"xspdBefore","after":"xspdAfter"}


def need(ok,error):
    if not ok:
        raise ValueError(error)


def same_scope(received,expected):
    return type(received) is dict and set(received)==set(expected) and all(
        type(received[key]) is type(value) and received[key]==value for key,value in expected.items())


class SpfcSpectralGate:
    def __init__(self, *, scope, invocations, input_pins, spectral, owner, assert_live):
        need(set(invocations)==set(input_pins)=={"Orion","M20"} and
             len(set(invocations.values()))==2,"ZTF_SPFC_XSPD_FIELDS")
        self._scope=dict(scope)
        self._invocations=dict(invocations)
        self._input_pins=dict(input_pins)
        self._spectral=spectral
        self._owner=owner
        self._live=assert_live
        self._prepared=spectral.configuration()
        self._verified={}
        self._consumed=0
        self._failed=False
        self._lock=Lock()

    def _identity(self,field,phase):
        return {**self._scope,"field":field,"phase":phase,"invocation":self._invocations[field]}

    def observe_export(self,binding,*,byte_length,sha256_hex):
        with self._lock:
            need(not self._failed and len(self._verified)<len(ORDER),"ZTF_SPFC_XSPD_EXPORT_ORDER")
            self._failed=True
            key=ORDER[len(self._verified)]
            expected=self._identity(*key)
            need(same_scope(binding,expected) and self._live(expected) is True,"ZTF_SPFC_XSPD_BINDING")
            proof=self._spectral.verify_export(binding,byte_length=byte_length,sha256_hex=sha256_hex)
            need(all(proof.get(name)==value for name,value in expected.items()) and
                 all(proof.get(name)==self._prepared[name] for name in
                     ("semanticCatalogSha256","grayFilterName","deviceQECurveName","spectralFragmentSha256")) and
                 proof.get("qeUnitary") is True,"ZTF_SPFC_XSPD_PROFILE")
            need(self._live(expected) is True,"ZTF_SPFC_XSPD_ADMISSION")
            self._verified[key]=dict(proof["exportPin"])
            self._failed=False
            return proof

    def consume_for_spfc(self,scope,phase):
        with self._lock:
            need(not self._failed and self._consumed<len(ORDER),"ZTF_SPFC_XSPD_CONSUME_ORDER")
            self._failed=True
            field,wanted_phase=ORDER[self._consumed]
            need(phase==wanted_phase and same_scope(scope,{
                **{key:self._scope[key] for key in ("operation","session","reservation","request","subjectSha256")},
                "field":field,"inputSha256":self._input_pins[field]}),
                "ZTF_SPFC_XSPD_CONSUME_SCOPE")
            key=(field,phase)
            need(key in self._verified,"ZTF_SPFC_XSPD_MISSING")
            expected=self._identity(field,phase)
            need(self._live(expected) is True,"ZTF_SPFC_XSPD_ADMISSION")
            slot={key:expected[key] for key in ("operation","session","reservation","request","field","invocation")}
            need(self._owner.stage_pin(slot,ROLES[phase])==self._verified[key],"ZTF_SPFC_XSPD_HELD_DRIFT")
            need(self._live(expected) is True,"ZTF_SPFC_XSPD_ADMISSION")
            self._consumed+=1
            self._failed=False
            return True

    def consumed_profiles(self):
        with self._lock:
            return [dict(field=field,phase=phase,**self._verified[field,phase])
                    for field,phase in ORDER[:self._consumed]]
