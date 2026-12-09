"""Use the real FD3 barrier and R4 observer on an isolated fixture."""

import json
import os
from contextlib import ExitStack
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path[:0]=[str(HERE),str(ROOT/"BKL046-MARS-DECam-R4-Firmato-Differenziale-20261209")]
sys.path.extend((str(ROOT/"BKL046-MARS-DECam-Ingresso-FD3-20261209"),
                 str(ROOT/"BKL046-MARS-DECam-Processo-Originale-20261209")))
from barriera import announce, original_identity, receive
from colleziona import collect
from evidenza import replica
from ingresso import run_original
from osserva import _observe_existing
from processo import OwnedProcess, sha256_file


ORIGINAL = """
from pathlib import Path
from time import monotonic, sleep
deadline=monotonic()+15
while not Path('exit.flag').is_file() and monotonic()<deadline:
    sleep(.03)
raise SystemExit(37 if Path('exit.flag').is_file() else 92)
"""


if __name__=="__main__":
    mode, location = sys.argv[1:3]
    state=replica(location)
    if mode=="collect":
        print(json.dumps(collect(state,**json.loads(sys.stdin.buffer.read()))))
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
                    self._custody=ExitStack()
                    self.owner=None

                @property
                def dispatch_may_have_started(self):
                    return self.owner is not None and self.owner.creation_entered

                def diagnostic_directory(self):
                    return Path(location).parent / "diagnostics"

                def emit(self, **row):
                    self._sink.write(json.dumps(row).encode("ascii")+b"\n")
                    self._sink.flush()

                def run(self, **envelope):
                    observe=self._custody.enter_context(_observe_existing(
                        state,**{key:envelope[key] for key in ("scope","ack","grant","guardian_pid")}))
                    facts=observe()["renderer"]
                    self.emit(status="BOUND_WITNESS",reservation=facts["reservation"],parentPid=facts["parentPid"])
                    frame=json.loads(self._source.readline())
                    assert frame=={"continue":"original-pipe"}
                    assert observe()["renderer"]==facts
                    if mode in ("interrupted","noHandle","beforeCreation"):
                        return self.interrupt(envelope["scope"], observe, facts)
                    self._custody.close()
                    self.emit(status="CUSTODY_WITNESS_COMPLETED",parentPid=facts["parentPid"])

                def interrupt(self, scope, observe, facts):
                    vendor=Path(sys.argv[4])
                    lock_source=vendor/"tools/scientific_transients/native_read_locks.py"
                    assert sha256_file(lock_source)=="e87c2880ef4f089da9da8709c23080fc7a495746be3f429840193c6dfc393bca"
                    sys.path.insert(0,str(vendor))
                    from tools.scientific_transients.native_read_locks import NativeReadLocks

                    output=self.diagnostic_directory()
                    output.mkdir()
                    held=output/"witness-material.bin"
                    held.write_bytes(b"held by the original parent")
                    guard=lambda:observe()["renderer"]==facts
                    self._locks=NativeReadLocks(
                        [dict(path=held.as_posix(),sha256=sha256_file(held),byteLength=held.stat().st_size)],
                        guard=guard)
                    python=Path(sys.executable)
                    image_pin="0"*64 if mode=="beforeCreation" else sha256_file(python)
                    self.owner=OwnedProcess(image=python,image_sha256=image_pin,session=scope["session"],
                                            assert_live=guard)
                    with (output/"child.out").open("xb") as out,(output/"child.err").open("xb") as err:
                        args=(str(python),"-I","-S","-B","-c",ORIGINAL)
                        options=dict(cwd=output,env=dict(os.environ),stdout=out,stderr=err)
                        if mode=="noHandle":
                            self.emit(status="CREATION_WITNESS")
                            with patch("processo.subprocess.Popen",side_effect=OSError("fixture: uncertain creation")):
                                self.owner.launch(args,**options)
                            raise AssertionError("Creation failure was ignored")
                        child=self.owner.launch(args,**options)
                    self.emit(status="OWNED_WITNESS",pid=child.pid)
                    assert self._source.readline()==b""
                    raise BrokenPipeError("fixture operator disconnected")
            run_original(subject,create_attempt=Witness)
        except ValueError as exc:
            errors={"malformedFD3":"DECAM_FD3_INPUT_ENDED","wrongSubject":"DECAM_FD3_HANDOFF_SUBJECT",
                    "beforeCreation":"DECAM_PROCESS_IMAGE_PIN"}
            assert str(exc)==errors.get(mode),exc
            raise SystemExit(17)
