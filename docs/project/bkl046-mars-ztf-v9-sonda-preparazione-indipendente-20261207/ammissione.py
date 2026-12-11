"""Check the exact R4 admission on each request from the original application."""
from hashlib import sha256
from time import monotonic
import re
import secrets

from conferma import OPERATION, PIPE_PREFIX, digest, peer_pid, require, wire

ORIENTATION_OPERATION = "BKL046_MARS_ZTF_ORIENTATION_ONLY"
SCHEMA = "BKL046_ZTF_LIVE_R4_V1"
LIMIT = 8192


class LiveAdmission:
    def __init__(self, *, scope, admission, nonce, endpoints, seconds, profile=None, operation=OPERATION, token=None):
        require(set(scope) == {"operation","reservation","request","session","subjectSha256"} and
                operation in {OPERATION,ORIENTATION_OPERATION} and
                admission["operation"] == scope["operation"] == operation and
                admission["reservation"] == scope["reservation"] and
                admission["session"] == scope["session"] and 0 < seconds <= 3600 and
                re.fullmatch(r"[a-f0-9]{32}",nonce), "ZTF_LIVE_R4_CONFIG")
        material = ("BKL046-ZTF-LIVE-R4:"+nonce).encode("ascii")
        self.endpoint = PIPE_PREFIX+sha256(material).hexdigest()[:32]
        require(self.endpoint not in endpoints, "ZTF_LIVE_R4_PIPE_ALIAS")
        self._scope = dict(scope)
        self._admission = dict(admission)
        require(token is None or re.fullmatch(r"[a-f0-9]{64}",token),"ZTF_LIVE_R4_TOKEN")
        self._token = secrets.token_hex(32) if token is None else token
        self._seconds = seconds
        self._used = False
        self._profile = profile

    def launch_pin(self):
        return dict(endpoint=self.endpoint,tokenSha256=digest(self._token.encode("ascii")))

    def serve(self, pipe, *, original, read_live):
        require(not self._used, "ZTF_LIVE_R4_REPLAY")
        self._used = True
        deadline = monotonic()+self._seconds

        def verify_peer():
            original.check()
            require(original.session == self._scope["session"] and peer_pid(pipe) == original.pid,
                    "ZTF_LIVE_R4_PEER")

        for seq in range(1,LIMIT+1):
            while True:
                left = deadline-monotonic()
                require(left >= 0.001, "ZTF_LIVE_R4_TIMEOUT")
                if pipe.poll(min(1,left)):
                    break
                original.check()
            verify_peer()
            request = pipe.recv_bytes(1024)
            common = dict(schema=SCHEMA,scope=self._scope,seq=seq)
            closing = request == wire(dict(action="close",**common))
            ordinary = request == wire(dict(action="check",**common))
            require(closing or ordinary or (self._profile is not None and request.startswith(b'{"action":"profile",')), "ZTF_LIVE_R4_REQUEST")
            require(closing or seq<LIMIT, "ZTF_LIVE_R4_LIMIT")
            require(read_live() == self._admission, "ZTF_LIVE_R4_ADMISSION_CHANGED")
            if not (closing or ordinary):
                evidence = self._profile.verify(original)
                require(request == wire(dict(action="profile",profile=evidence,**common)),
                        "ZTF_LIVE_R4_PROFILE_REQUEST")
                require(read_live() == self._admission, "ZTF_LIVE_R4_ADMISSION_CHANGED")
            verify_peer()
            require(monotonic()<deadline, "ZTF_LIVE_R4_TIMEOUT")
            reply = wire(dict(requestSha256=digest(request),schema=SCHEMA,seq=seq,token=self._token))
            pipe.send_bytes(f"{len(reply):04x}".encode("ascii")+reply)
            if closing:
                return seq-1
        raise ValueError("ZTF_LIVE_R4_LIMIT")