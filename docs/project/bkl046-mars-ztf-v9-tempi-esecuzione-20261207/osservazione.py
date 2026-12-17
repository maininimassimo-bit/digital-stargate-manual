"""Read a separately authenticated observation for the vault's pending permit."""
from base64 import b64decode,b64encode
from hashlib import file_digest,sha256
import json
from pathlib import Path
import subprocess
from time import monotonic_ns

from conferma import OPERATION,require,wire
from fonte_r4 import identity,open_record
from vault_dpapi import NODE,NODE_PIN,utc_ms,validate_body

CHECKER=Path(__file__).with_name("verifica-osservazione.cjs")
CHECKER_PIN="680ccf7e341b1cc477f2a10dd99b036ea20bcd4aca5df60a48b43c33e3f2d070"


def bind_observation(*,scope,observer_public,observer_sha256,operator_public,read_live,
                     read_packet,expected_action):
    keys={"operation","reservation","session","sessionNonce","operatorGrantSha256",
          "activeSha256","originalSha256","originalParentPid"}
    require(set(scope)==keys and scope["operation"]==OPERATION and
        expected_action in {"START_NATIVE","CLOSE_NATURAL"},"ZTF_OBSERVER_CONFIGURATION")
    scope=dict(scope)
    last_wall=utc_ms()
    start_tick=monotonic_ns()//1000000
    start_wall=last_wall
    last_observed=0

    def current():
        nonlocal last_wall
        now=utc_ms()
        tick=monotonic_ns()//1000000
        require(now>=last_wall and tick>=start_tick,"ZTF_OBSERVER_CLOCK")
        last_wall=now
        observed=read_live()
        require(all(observed.get(key)==value for key,value in scope.items()
                    if key not in {"sessionNonce","operatorGrantSha256"}),"ZTF_OBSERVER_R4_DRIFT")
        return max(now,start_wall+tick-start_tick)

    def read_authorized():
        nonlocal last_observed
        current()
        packet=read_packet()
        require(type(packet) is bytes and 0<len(packet)<=8192,"ZTF_OBSERVER_PACKET_SIZE")
        request=wire(dict(scope=scope,observerPublic=observer_public,observerSha256=observer_sha256,
            operatorPublic=operator_public,packet=b64encode(packet).decode("ascii"),action=expected_action))
        snapshots={path:identity(path) for path in (NODE,CHECKER)}
        with open_record(NODE) as executable,open_record(CHECKER) as verifier:
            require(file_digest(executable,"sha256").hexdigest()==NODE_PIN and
                file_digest(verifier,"sha256").hexdigest()==CHECKER_PIN and
                all(identity(path)==old for path,old in snapshots.items()),"ZTF_OBSERVER_RUNTIME")
            result=subprocess.run([str(NODE),str(CHECKER)],input=request,capture_output=True,check=True,
                timeout=3,creationflags=subprocess.CREATE_NO_WINDOW)
            require(all(identity(path)==old for path,old in snapshots.items()),"ZTF_OBSERVER_RUNTIME")
        require(not result.stderr and 0<len(result.stdout)<=8192,"ZTF_OBSERVER_REPLY")
        answer=json.loads(result.stdout)
        require(answer["ok"] is True,answer.get("reason","ZTF_OBSERVER_REFUSED"))
        report=answer["result"]
        now=current()
        require(last_observed<=report["observedAtMs"]<=now<report["validUntilMs"],"ZTF_OBSERVER_STALE")
        raw=b64decode(report["permit"],validate=True)
        validate_body(raw)
        last_observed=report["observedAtMs"]
        return raw

    return read_authorized
