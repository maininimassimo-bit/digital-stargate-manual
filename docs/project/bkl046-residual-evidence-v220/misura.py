from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import time

root=Path(__file__).resolve().parent
out,node=map(Path,sys.argv[1:])
spec=json.loads((root/"protocollo.json").read_bytes())
for leaf,pin in spec["pins"].items():
    assert sha256((root/leaf).read_bytes()).hexdigest()==pin
code=root/"console_client.py"
namespace={}
exec(compile(code.read_bytes(),str(code),"exec"),namespace)
out.mkdir()
for name in ("success","stale"):
    folder=out/name
    folder.mkdir()
    peer=subprocess.Popen([str(node),str(root/"peer_fixture.cjs"),str(folder),name],
                          creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        leaf=folder/"policy-fixture.json"
        deadline=time.monotonic()+5
        while not leaf.exists() or not leaf.read_bytes():
            assert peer.poll() is None and time.monotonic()<deadline
            time.sleep(.02)
        policy=dict(console=json.loads(leaf.read_bytes()),subjectSha256="b"*64,node=str(node),
                    nodeSha256=spec["nodeSha256"],consoleWire=str(root/"console_wire.cjs"))
        subject=dict(memberSha256={f"runtime/{name}":spec["pins"][name]
                                  for name in ("console_wire.cjs","console_firmata.cjs")})
        observe=namespace["observer"](policy,subject)
        owned=dict(hwnd=432,pid=51,creationFiletime="134398481352154997")
        binding=dict(reservation="17d2152d-42ec-4628-a4e9-2a0c4b563cda",
                     descriptorSha256="c"*64,generation="e"*64)
        try:
            result=observe(owned,binding)
        except ValueError as error:
            assert name=="stale" and str(error)=="signed console observation unavailable"
        else:
            assert name=="success" and result["identity"]==owned and result["text"]=="fixture native marker"
            assert result["receiptSha256"]=="c"*64
            try:
                observe(owned,binding)
            except ValueError as error:
                assert str(error)=="console request already consumed"
            else:
                raise AssertionError("second console request consumed")
        assert peer.wait(timeout=5)==0
    finally:
        if peer.poll() is None:
            peer.wait(timeout=12)
        private=folder/"test-owner.pem"
        if private.exists(): private.unlink()
report=dict(schema="BKL046_DRIZZLE_PROVIDER_BRIDGE_TEST_V1",nodeAndPythonActual=True,
            distinctPeerProcess=True,observationSimulated=True,scenarios=["signed-exchange","stale-reply","second-request"],
            nativeExecutions=0,admissionRequested=False,scientificClosures=0)
(out/"riepilogo.json").write_bytes((json.dumps(report,sort_keys=True)+"\n").encode())
print(json.dumps(report,sort_keys=True))
