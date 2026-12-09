"""Use the real FD3 barrier and R4 observer on an isolated fixture."""

import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path[:0]=[str(HERE),str(ROOT/"BKL046-MARS-DECam-R4-Firmato-Differenziale-20261209"),str(ROOT/"BKL046-MARS-DECam-Ingresso-FD3-20261209")]
from barriera import announce, original_identity, receive
from rileggi import execute
from evidenza import replica
from ingresso import run_original
from osserva import _observe_existing


if __name__=="__main__":
    mode, location = sys.argv[1:3]
    state=replica(location)
    if mode in {"collect","sample"}:
        print(json.dumps(execute(state,mode,sys.stdin.buffer.read(4097))))
    else:
        try:
            if mode=="malformedFD3":
                identity=original_identity()
                announce(dict(identity,pid=identity["pid"]+1))
                receive(0)
                raise AssertionError("Wrong producer identity was accepted")
            subject=sys.argv[3]
            class Witness:
                def __init__(self, *, source, sink):
                    self._source,self._sink=source,sink

                def emit(self, **row):
                    self._sink.write(json.dumps(row).encode("ascii")+b"\n")
                    self._sink.flush()

                def run(self, **envelope):
                    with _observe_existing(state,**{key:envelope[key] for key in ("scope","ack","grant","guardian_pid")}) as observe:
                        facts=observe()["renderer"]
                        self.emit(status="BOUND_WITNESS",reservation=facts["reservation"],parentPid=facts["parentPid"])
                        frame=json.loads(self._source.readline())
                        assert frame=={"continue":"original-pipe"}
                        assert observe()["renderer"]==facts
                        self.emit(status="CUSTODY_WITNESS_COMPLETED",parentPid=facts["parentPid"])
            run_original(subject,create_attempt=Witness)
        except ValueError as exc:
            errors={"malformedFD3":"DECAM_FD3_INPUT_ENDED","wrongSubject":"DECAM_FD3_HANDOFF_SUBJECT"}
            assert str(exc)==errors.get(mode),exc
            raise SystemExit(17)
