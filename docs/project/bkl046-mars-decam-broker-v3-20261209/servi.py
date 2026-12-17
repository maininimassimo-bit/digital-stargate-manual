"""Pin both original process handles around each DECam signer request."""
from hashlib import sha256
import json
from os import getpid
import re
from uuid import UUID
from pathlib import Path
from time import time_ns

from broker_pipe import address, need, serve, transact_client, transact_server

SOURCE=Path("O:/BKL046-MARS-roundtrip-padre-figlio-v1/identita.py")
raw=SOURCE.read_bytes()
need(sha256(raw).hexdigest()=="3ec43f484c239bdf6d002d1b455fb033baee84c1ba13a2bf324aa92703c15eca",
     "DECAM_BROKER_IDENTITY_SOURCE")
identity={"__file__":str(SOURCE)}
exec(compile(raw,str(SOURCE),"exec"),identity)
LiveProcess=identity["LiveProcess"]
ACTIONS=("START_NATIVE","CLOSE_NATURAL")
OPERATION="BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001"


def encode(row):
    return json.dumps(row,ensure_ascii=True,allow_nan=False,sort_keys=True,separators=(",",":")).encode()


def check_live(handle,expected):
    need(handle.observe()==expected,"DECAM_BROKER_ORIGINAL_PROCESS")
    return True


def check_binding(name, scope, operator, fixture):
    reservation = UUID(scope["reservation"])
    nonce = scope["enrollmentNonce"]
    suffix = "-fixture-" if fixture else "-"
    need(set(scope) == {"operation", "reservation", "session", "enrollmentNonce"}
         and scope["operation"] == OPERATION and reservation.version == 4
         and str(reservation) == scope["reservation"] and type(scope["session"]) is int
         and scope["session"] == operator["session"] and scope["session"] > 0
         and re.fullmatch("[0-9a-f]{32}", nonce)
         and name == address + suffix + nonce, "DECAM_BROKER_BINDING")


def scope_request(raw,action,scope):
    request=json.loads(raw)
    need(type(request) is dict and encode(request)==raw and request.get("action")==action and
         all(type(request.get(key)) is type(scope[key]) and request[key]==scope[key]
             for key in ("operation", "reservation", "session")),
         "DECAM_BROKER_REQUEST_SCOPE")
    return request


def serve_permits(name,*,service_sid,operator_sid,operator,broker,scope,expires_ms,respond,ready,
                  fixture=False):
    check_binding(name, scope, operator, fixture)
    need(getpid()==broker["pid"] and broker["pid"]!=operator["pid"],"DECAM_BROKER_SERVER_SCOPE")
    need(fixture or (broker["session"]==0 and operator["session"]>0),"DECAM_BROKER_DESKTOP_SCOPE")

    def time_left():
        remaining = expires_ms - time_ns() // 1_000_000 if type(expires_ms) is int else 0
        need(0 < remaining <= 86_400_000, "DECAM_BROKER_ENROLLMENT_EXPIRED")
        return remaining / 1000

    with LiveProcess(operator["pid"]) as original, LiveProcess(broker["pid"]) as self_handle:
        check_live(original,operator)
        check_live(self_handle,broker)
        for action in ACTIONS:
            time_left()
            with serve(name,service_sid=service_sid,operator_sid=operator_sid,fixture=fixture) as handle:
                check_live(original,operator)
                ready(action)

                def correct_client(pid):
                    return pid==operator["pid"] and check_live(original,operator)

                def issue(raw,pid):
                    need(correct_client(pid),"DECAM_BROKER_CLIENT_SCOPE")
                    check_live(self_handle,broker)
                    request=scope_request(raw,action,scope)
                    time_left()
                    reply=respond(request,pid)
                    time_left()
                    check_live(original,operator)
                    check_live(self_handle,broker)
                    return reply

                transact_server(handle,expected_client=correct_client,respond=issue,accept_seconds=time_left())
            check_live(original,operator)


def request_permits(name,*,requests,operator,broker,scope,verify,ready,fixture=False):
    check_binding(name, scope, operator, fixture)
    need(getpid()==operator["pid"] and broker["pid"]!=operator["pid"],"DECAM_BROKER_OPERATOR_SCOPE")
    need(fixture or (broker["session"]==0 and operator["session"]>0),"DECAM_BROKER_DESKTOP_SCOPE")
    with LiveProcess(broker["pid"]) as original, LiveProcess(operator["pid"]) as self_handle:
        check_live(original,broker)
        check_live(self_handle,operator)
        for action in ACTIONS:
            request=scope_request(encode(ready(action,requests[action])),action,scope)

            def verify_bound(reply):
                check_live(self_handle,operator)
                check_live(original,broker)
                return verify(request,reply) is True and check_live(original,broker)

            need(transact_client(name,encode(request),expected_server=broker["pid"],verify_reply=verify_bound,
                                 fixture=fixture),"DECAM_BROKER_REPLY_NOT_VERIFIED")
