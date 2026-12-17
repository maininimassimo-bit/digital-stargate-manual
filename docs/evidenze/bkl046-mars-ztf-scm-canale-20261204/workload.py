"""Two-permit service workload over the project-local Win32 broker transport."""
from hashlib import sha256
import json
import re

SCHEMA="BKL046_ZTF_SERVICE_PERMIT_REQUEST_V1"
ACTIONS=("START_NATIVE","CLOSE_NATURAL")
OPERATION="BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC"


def canonical(value):
    return json.dumps(value,ensure_ascii=True,allow_nan=False,sort_keys=True,
                      separators=(",",":")).encode("ascii")


class PermitWorkload:
    def __init__(self, *, pipe, issuer, peer_is_original, still_admitted, reservation, enrollment_nonce):
        if (not re.fullmatch(r"[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}",reservation) or
                not re.fullmatch(r"[a-f0-9]{32}",enrollment_nonce)):
            raise ValueError("ZTF_SVC_SCOPE")
        self.pipe=pipe
        self.issuer=issuer
        self.peer_is_original=peer_is_original
        self.still_admitted=still_admitted
        self.reservation=reservation
        self.enrollment_nonce=enrollment_nonce
        self.phase=0
        self.failed=False

    def serve_next(self, handle):
        if self.failed or self.phase>=len(ACTIONS):
            raise ValueError("ZTF_SVC_FENCED")
        action=ACTIONS[self.phase]

        def peer_live(pid):
            return self.peer_is_original(pid) is True and self.still_admitted(self.reservation) is True

        def respond(body,pid):
            record=json.loads(body)
            if (type(record) is not dict or set(record)!={"schema","enrollmentNonce","permit"} or
                    canonical(record)!=body or record["schema"]!=SCHEMA or
                    record["enrollmentNonce"]!=self.enrollment_nonce):
                raise ValueError("ZTF_SVC_REQUEST_SCOPE")
            permit=record["permit"]
            if (type(permit) is not dict or permit.get("operation")!=OPERATION or
                    permit.get("action")!=action or permit.get("reservation")!=self.reservation):
                raise ValueError("ZTF_SVC_REQUEST_PHASE")
            if not peer_live(pid):
                raise ValueError("ZTF_SVC_PEER_LOST")
            reply=self.issuer(permit)
            if not peer_live(pid):
                raise ValueError("ZTF_SVC_PEER_LOST_DURING_SIGN")
            if type(reply) is not bytes or not 1<=len(reply)<=4096:
                raise ValueError("ZTF_SVC_ISSUER_REPLY")
            return reply

        try:
            participant=self.pipe.transact_server(handle,expected_client=peer_live,respond=respond)
            if not peer_live(participant):
                raise ValueError("ZTF_SVC_PEER_LOST_AFTER_ACK")
            self.phase+=1
        except BaseException:
            self.failed=True
            raise
        return action
