"""Collect the admitted R4 parent binding from installed records and process handles."""

import json
import os
from pathlib import Path
import sys

from barriera import CURRENT_SHA, MANIFEST_SHA, OPERATION, need, unique
from osserva import ROOT, _observe_existing, digest, reads, session_of


def collect(state, ack, *, request, nonce, reviewed_ui, invocations):
    need(ack.get("status")=="ORIGINAL_BOUND" and ack.get("callerPid")==os.getppid(),
         "DECAM_FD3_COLLECTOR_CALLER")
    active=reads.read_stable(Path(state)/"active.json")
    lease=json.loads(active[0],object_pairs_hook=unique)
    guardian=lease["coordinatorPid"]
    opened,acquired,original=reads.read_records(Path(state),guardian)
    need(active==opened and acquired[0]==active[0],"DECAM_FD3_COLLECTOR_DRIFT")
    scope=dict(operation=OPERATION,reservation=lease["reservation"],request=request,
               session=session_of(ack["pid"]),originalParentPid=ack["pid"],
               originalParentFiletime=ack["creationFiletime"])
    grant=dict(operation=OPERATION,reservation=scope["reservation"],milestone="BKL-046",guardianPid=guardian,
               currentSha256=CURRENT_SHA,r4ManifestSha256=MANIFEST_SHA,activeSha256=digest(active[0]),
               originalSha256=digest(original[0]))
    with _observe_existing(Path(state),scope=scope,ack=ack,grant=grant,guardian_pid=guardian,
                           parent_pid=ack["pid"]) as observe:
        need(observe()["node"]["originalParentPid"]==ack["pid"],"DECAM_FD3_COLLECTOR_ORIGINAL")
        return dict(scope=scope,grant=grant,guardian_pid=guardian,nonce=nonce,reviewed_ui=reviewed_ui,
                    invocations=invocations)


if __name__=="__main__":
    raw=sys.stdin.buffer.read(4097)
    need(0<len(raw)<=4096,"DECAM_FD3_COLLECTOR_SIZE")
    value=json.loads(raw,object_pairs_hook=unique)
    print(json.dumps(collect(ROOT/"state",**value),sort_keys=True))
