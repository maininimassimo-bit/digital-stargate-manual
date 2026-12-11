"""Exercise the PJSR host contract over a real local Windows pipe."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from uuid import uuid4

HERE=Path(__file__).parent
sys.path.insert(0,str(HERE))
from conferma import PIPE_PREFIX, peer_pid
from pipe_locale import LocalPipe

with tempfile.TemporaryDirectory(prefix="host-lab-",dir=HERE) as name:
    reservation=str(uuid4())
    root=Path(name)/reservation
    root.mkdir()
    raw=b"<xspd/>"
    (root/"ztf-fragment.xspd").write_bytes(raw)
    (root/"filters-after.xspd").write_bytes(bytes(1048577))
    endpoint=PIPE_PREFIX+uuid4().hex
    with LocalPipe(endpoint) as pipe:
        pipe.begin_accept()
        with subprocess.Popen([sys.argv[1],str(HERE/"collauda.cjs")],
                              stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE) as test:
            test.stdin.write(json.dumps(dict(root=root.as_posix(),reservation=reservation,
                endpoint=endpoint,digest=sha256(raw).hexdigest())).encode("ascii"))
            test.stdin.close()
            test.stdin=None
            try:
                pipe.accept(4)
                assert peer_pid(pipe)==test.pid
                assert pipe.poll(4) and pipe.recv_bytes(16)==b"hello"
                pipe.send_bytes(b'000f{"result":"ok"}')
                assert pipe.poll(4) and pipe.recv_bytes(16)==b"second"
                pipe.send_bytes(b"0801")
                stdout,stderr=test.communicate(timeout=6)
                assert not stderr and test.returncode==0,(stdout,stderr)
            finally:
                if test.poll() is None:
                    test.kill()
            print(json.dumps({**json.loads(stdout), "peerPidVerified":True,
                              "pixInsightStarted":False,"r4AdmissionRequested":False}))
