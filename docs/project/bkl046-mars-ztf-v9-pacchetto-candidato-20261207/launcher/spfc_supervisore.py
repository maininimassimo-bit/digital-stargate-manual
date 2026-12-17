"""Process-bound SPFC supervisor transport and stage ordering."""
from hashlib import sha256
import json
import re
import secrets
from time import monotonic

CHUNK=1024
LIMIT=16384
PIN=re.compile(r"[a-f0-9]{64}")


def need(ok,error):
    if not ok:
        raise ValueError(error)


def digest(raw):
    return sha256(raw).hexdigest()


def wire(value):
    return json.dumps(value,ensure_ascii=True,allow_nan=False,sort_keys=True,separators=(",",":")).encode("ascii")


def unique(pairs):
    record=dict(pairs)
    need(len(record)==len(pairs),"ZTF_SPFC_SUPERVISOR_DUPLICATE_KEY")
    return record


class SpfcSupervisor:
    def __init__(self, *, scope, plan, nonce, used_endpoints, baseline, source, spectra, live_seconds):
        field=plan["field"]
        need(field in {"Orion","M20"} and type(plan["inputFitsSha256"]) is str and
             PIN.fullmatch(plan["inputFitsSha256"]) and isinstance(nonce,str) and
             re.fullmatch(r"[a-f0-9]{32}",nonce) and 0<live_seconds<=3600,"ZTF_SPFC_SUPERVISOR_CONFIG")
        material=f"BKL046-ZTF-SPFC:{field}:{nonce}".encode("ascii")
        self.endpoint=r"\\.\pipe\BKL046-MARS-PIPE-"+digest(material)[:32]
        need(self.endpoint not in used_endpoints,"ZTF_SPFC_SUPERVISOR_PIPE_ALIAS")
        self._scope={**scope,"field":field,"inputSha256":plan["inputFitsSha256"]}
        self._plan=dict(plan)
        self._baseline=baseline
        self._source=source
        self._spectra=spectra
        self._live_seconds=live_seconds
        self._token=secrets.token_hex(32)
        self._state="NEW"
        self._ordinal=0
        self._marks={}
        self._used=False

    def launch_pin(self):
        return dict(endpoint=self.endpoint,tokenSha256=digest(self._token.encode("ascii")))

    def serve(self,pipe,*,assert_peer_and_admission):
        need(not self._used,"ZTF_SPFC_SUPERVISOR_REPLAY")
        self._used=True
        deadline=monotonic()+self._live_seconds

        def guard():
            need(assert_peer_and_admission(self._scope.copy()) is True,"ZTF_SPFC_SUPERVISOR_AUTHORITY")

        def receive(maximum):
            while True:
                guard()
                left=deadline-monotonic()
                need(left>0,"ZTF_SPFC_SUPERVISOR_TIMEOUT")
                if pipe.poll(min(1,left)):
                    guard()
                    return pipe.recv_bytes(maximum)

        for sequence in range(1,21):
            header_raw=receive(512)
            header=json.loads(header_raw,object_pairs_hook=unique)
            need(type(header) is dict and set(header)=={"schema","seq","byteLength","sha256"} and
                 header_raw==wire(header) and header["schema"]=="BKL046_ZTF_SPFC_REQUEST_V1" and
                 type(header["seq"]) is int and header["seq"]==sequence and
                 type(header["byteLength"]) is int and 0<header["byteLength"]<=LIMIT and
                 isinstance(header["sha256"],str) and PIN.fullmatch(header["sha256"]),
                 "ZTF_SPFC_SUPERVISOR_HEADER")
            data=bytearray()
            while len(data)<header["byteLength"]:
                size=min(CHUNK,header["byteLength"]-len(data))
                chunk=receive(size)
                need(len(chunk)==size and all(32<=byte<=126 for byte in chunk),"ZTF_SPFC_SUPERVISOR_CHUNK")
                data.extend(chunk)
            need(digest(data)==header["sha256"],"ZTF_SPFC_SUPERVISOR_PIN")
            request=json.loads(data,object_pairs_hook=unique)
            need(type(request) is dict and set(request)=={"action","scope","detail"} and
                 request["scope"]==self._scope and type(request["detail"]) is dict,"ZTF_SPFC_SUPERVISOR_SCOPE")
            guard()
            result=self._dispatch(request["action"],request["detail"])
            guard()
            response=wire(dict(schema="BKL046_ZTF_SPFC_REPLY_V1",seq=sequence,token=self._token,
                               requestSha256=header["sha256"],result=result))
            need(0<len(response)<=2048,"ZTF_SPFC_SUPERVISOR_REPLY")
            pipe.send_bytes(f"{len(response):04x}".encode("ascii")+response)
            if self._state=="VERIFIED":
                return result
        raise ValueError("ZTF_SPFC_SUPERVISOR_TOO_MANY_REQUESTS")

    def _dispatch(self,action,detail):
        plan=self._plan
        state=self._state
        if action in ("reference","source"):
            need((action=="reference" and state=="NEW") or (action=="source" and state=="REFERENCED"),
                 "ZTF_SPFC_SUPERVISOR_ORDER")
            need(detail=={"input":plan["inputFits"]} and self._source(self._scope.copy(),action) is True,
                 "ZTF_SPFC_SUPERVISOR_SOURCE")
            self._state="REFERENCED"
            return True
        if action=="spectra":
            need(detail=={"filter":plan["grayFilterName"],"qe":plan["deviceQECurveName"]} and
                 state in {"REFERENCED","CALIBRATED"},"ZTF_SPFC_SUPERVISOR_ORDER")
            phase="before" if state=="REFERENCED" else "after"
            need(self._spectra(self._scope.copy(),phase) is True,"ZTF_SPFC_SUPERVISOR_SPECTRA")
            self._state="PROFILE_BEFORE" if phase=="before" else "PROFILE_AFTER"
            return True
        if action=="mark":
            marks={"PROFILE_BEFORE":("SPFC_CALIBRATION_START","CALIBRATING"),
                   "CALIBRATING":("SPFC_CALIBRATION_END","CALIBRATED"),
                   "HELD":("SPFC_XISF_READBACK","REREAD")}
            need(state in marks and detail=={"name":marks[state][0]},"ZTF_SPFC_SUPERVISOR_ORDER")
            self._ordinal+=1
            self._marks[marks[state][0]]=self._ordinal
            self._state=marks[state][1]
            return self._ordinal
        if action in ("reserve","hold"):
            need(detail=={"path":plan["outputXisf"]} and
                 ((action=="reserve" and state=="PROFILE_AFTER") or (action=="hold" and state=="RESERVED")),
                 "ZTF_SPFC_SUPERVISOR_ORDER")
            if action=="reserve":
                self._baseline.reserve_output(detail["path"])
                self._state="RESERVED"
                return True
            result=self._baseline.hold_output(detail["path"])
            self._state="HELD"
            return result
        need(action=="readback" and state=="REREAD" and set(detail)=={"observation"} and
             type(detail["observation"]) is dict,"ZTF_SPFC_SUPERVISOR_ORDER")
        obs=detail["observation"]
        need(obs.get("startOrdinal")==self._marks["SPFC_CALIBRATION_START"] and
             obs.get("endOrdinal")==self._marks["SPFC_CALIBRATION_END"] and
             isinstance(obs.get("xisfReadback"),dict) and
             obs["xisfReadback"].get("endOrdinal")==self._marks["SPFC_XISF_READBACK"],
             "ZTF_SPFC_SUPERVISOR_ORDINAL")
        result=self._baseline.verify_readback(obs)
        self._state="VERIFIED"
        return result
