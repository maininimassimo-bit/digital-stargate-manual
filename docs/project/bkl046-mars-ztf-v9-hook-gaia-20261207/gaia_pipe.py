"""Receive Gaia evidence from the original admitted child and return the custody pin."""
from hashlib import sha256
import json
import re
import secrets

LIMIT=8192
CHUNK=1024
PIN=re.compile(r"[a-f0-9]{64}")


def digest(raw):
    return sha256(raw).hexdigest()


def wire(record):
    return json.dumps(record,ensure_ascii=True,allow_nan=False,sort_keys=True,separators=(",",":")).encode("ascii")


def check(ok,reason):
    if not ok:
        raise ValueError(reason)


class GaiaChannel:
    def __init__(self,nonce,other_endpoints):
        check(isinstance(nonce,str) and re.fullmatch(r"[a-f0-9]{32}",nonce),"ZTF_GAIA_CHANNEL_NONCE")
        address=digest(("BKL046-ZTF-GAIA:"+nonce).encode("ascii"))[:32]
        self.endpoint=r"\\.\pipe\BKL046-MARS-PIPE-"+address
        check(self.endpoint not in other_endpoints,"ZTF_GAIA_CHANNEL_COLLISION")
        self._token=secrets.token_hex(32)
        self._used=False

    def launch_pin(self):
        return dict(endpoint=self.endpoint,tokenSha256=digest(self._token.encode("ascii")))

    def serve(self,pipe,*,assert_peer_and_admission,capture_observation):
        check(not self._used,"ZTF_GAIA_CHANNEL_REPLAY")
        self._used=True

        def receive(maximum):
            check(assert_peer_and_admission() is True,"ZTF_GAIA_CHANNEL_AUTHORITY")
            check(pipe.poll(3),"ZTF_GAIA_CHANNEL_TIMEOUT")
            raw=pipe.recv_bytes(maximum)
            check(assert_peer_and_admission() is True,"ZTF_GAIA_CHANNEL_AUTHORITY")
            return raw

        header_raw=receive(512)
        header=json.loads(header_raw)
        check(type(header) is dict and set(header)=={"schema","byteLength","sha256"} and
              header_raw==wire(header) and header["schema"]=="BKL046_ZTF_GAIA_PUSH_V1" and
              type(header["byteLength"]) is int and 0<header["byteLength"]<=LIMIT and
              type(header["sha256"]) is str and PIN.fullmatch(header["sha256"]),"ZTF_GAIA_CHANNEL_HEADER")
        evidence=bytearray()
        while len(evidence)<header["byteLength"]:
            count=min(CHUNK,header["byteLength"]-len(evidence))
            chunk=receive(count)
            check(len(chunk)==count and all(32<=byte<=126 for byte in chunk),"ZTF_GAIA_CHANNEL_CHUNK")
            evidence.extend(chunk)
        check(digest(evidence)==header["sha256"],"ZTF_GAIA_CHANNEL_EVIDENCE_PIN")
        check(assert_peer_and_admission() is True,"ZTF_GAIA_CHANNEL_AUTHORITY")
        verified=capture_observation(bytes(evidence))
        pin=verified["capture"]
        check(verified["catalogProfileVerified"] is True and verified["queryCones"]==17 and
              pin["byteLength"]==len(evidence) and pin["sha256"]==header["sha256"] and
              re.fullmatch(r"ntfs:[0-9a-f]{16}:[0-9a-f]{32}",pin["objectId"]),"ZTF_GAIA_CHANNEL_CUSTODY")
        check(assert_peer_and_admission() is True,"ZTF_GAIA_CHANNEL_AUTHORITY")
        reply=wire(dict(schema="BKL046_ZTF_GAIA_HELD_V1",token=self._token,**verified))
        check(0<len(reply)<=2048,"ZTF_GAIA_CHANNEL_REPLY")
        pipe.send_bytes(f"{len(reply):04x}".encode("ascii")+reply)
        return pin
