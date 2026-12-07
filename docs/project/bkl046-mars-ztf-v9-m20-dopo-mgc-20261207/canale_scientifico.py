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


def serve_bound_stage(pipe, *, protocol, scope, token, live_seconds,
                      assert_peer_and_admission, dispatch, completed, max_requests=20):
    need(type(max_requests) is int and 1<=max_requests<=160,"ZTF_SUPERVISOR_REQUEST_CAP")
    deadline=monotonic()+live_seconds

    def guard():
        need(assert_peer_and_admission(scope.copy()) is True,f"ZTF_{protocol}_SUPERVISOR_AUTHORITY")

    def receive(maximum):
        while True:
            guard()
            left=deadline-monotonic()
            need(left>0,f"ZTF_{protocol}_SUPERVISOR_TIMEOUT")
            if pipe.poll(min(1,left)):
                guard()
                return pipe.recv_bytes(maximum)

    for sequence in range(1,max_requests+1):
        header_raw=receive(512)
        header=json.loads(header_raw,object_pairs_hook=unique)
        need(type(header) is dict and set(header)=={"schema","seq","byteLength","sha256"} and
             header_raw==wire(header) and header["schema"]==f"BKL046_ZTF_{protocol}_REQUEST_V1" and
             type(header["seq"]) is int and header["seq"]==sequence and
             type(header["byteLength"]) is int and 0<header["byteLength"]<=LIMIT and
             isinstance(header["sha256"],str) and PIN.fullmatch(header["sha256"]),
             f"ZTF_{protocol}_SUPERVISOR_HEADER")
        data=bytearray()
        while len(data)<header["byteLength"]:
            size=min(CHUNK,header["byteLength"]-len(data))
            chunk=receive(size)
            need(len(chunk)==size and all(32<=byte<=126 for byte in chunk),f"ZTF_{protocol}_SUPERVISOR_CHUNK")
            data.extend(chunk)
        need(digest(data)==header["sha256"],f"ZTF_{protocol}_SUPERVISOR_PIN")
        request=json.loads(data,object_pairs_hook=unique)
        need(type(request) is dict and set(request)=={"action","scope","detail"} and
             request["scope"]==scope and type(request["detail"]) is dict,f"ZTF_{protocol}_SUPERVISOR_SCOPE")
        guard()
        result=dispatch(request["action"],request["detail"])
        guard()
        response=wire(dict(schema=f"BKL046_ZTF_{protocol}_REPLY_V1",seq=sequence,token=token,
                           requestSha256=header["sha256"],result=result))
        need(0<len(response)<=2048,f"ZTF_{protocol}_SUPERVISOR_REPLY")
        pipe.send_bytes(f"{len(response):04x}".encode("ascii")+response)
        if completed():
            return result
    raise ValueError(f"ZTF_{protocol}_SUPERVISOR_TOO_MANY_REQUESTS")

