from hashlib import sha256
import json
from pathlib import Path
import sys
from uuid import uuid4

from ingresso import prepare, HERE, IMAGE, R4, FLAGS

canonical = R4 / "state/active.json"
before = canonical.read_bytes()
scope = dict(operation="BKL046_MARS_PJSR_PIPE_WITNESS_DSG_SHARED_1719_001",
             reservation=str(uuid4()),session=2,request=uuid4().hex,nonce=uuid4().hex,
             descriptorSha256="bbc407edd5284d4b74b8ed7347ff87e9f0876b585218f4cfce19a7fba65b0a84")
grant = dict(milestone="BKL-046",operation=scope["operation"],reservation=scope["reservation"],
             activeSha256="a"*64,originalSha256="b"*64)
live = False

def verify(s,g):
    return live and s==scope and g==grant

class Account:
    def __init__(self):
        self.rows = []

    def expect(self,check,exception,message=None):
        try:
            check()
        except exception as exc:
            assert message is None or str(exc)==message, exc
            self.rows.append(message or type(exc).__name__)
        else:
            raise AssertionError(message or exception)

checks = Account()
def stage():
    with prepare(scope,grant,verified_admission=verify):
        pass

checks.expect(stage,ValueError,"WITNESS_ADMISSION")
root = HERE / "runs" / scope["reservation"]
assert not root.exists()
live = True
with prepare(scope,grant,verified_admission=verify) as (take, info):
    script = root / "witness.js"
    assert sha256(script.read_bytes()).hexdigest()==info["scriptSha256"]
    assert script.read_bytes().startswith(b"#engine v8\n")
    checks.expect(lambda:script.write_bytes(b"changed"),PermissionError)
    checks.expect(lambda:script.rename(root/"replacement.js"),PermissionError)
    checks.expect(lambda:root.rename(root.with_name("other")),PermissionError)
    args, cwd = take()
    assert args==(str(IMAGE),*FLAGS,"-r="+str(script)) and cwd==str(root)
    checks.expect(take,ValueError,"WITNESS_NATIVE_COMMAND_ALREADY_TAKEN")
checks.expect(take,ValueError,"WITNESS_NATIVE_CUSTODY_ENDED")
checks.expect(stage,FileExistsError)
scope["reservation"] = grant["reservation"] = str(uuid4())
with prepare(scope,grant,verified_admission=verify) as (take, info):
    live = False
    checks.expect(take,ValueError,"WITNESS_NATIVE_LEASE_LOST")
    live = True
    checks.expect(take,ValueError,"WITNESS_NATIVE_CUSTODY_ENDED")
assert canonical.read_bytes()==before
result = dict(schema="BKL046_MARS_PJSR_NATIVE_ENTRY_FIXTURE_V1",checks=checks.rows,
              installedRuntimeAndR4PinsVerified=True,pjsrArgvPrepared=True,canonicalUnchanged=True,
              grantSimulated=True,nativePixInsightStarted=False)
raw=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode()
with Path(sys.argv[1]).open("xb") as file:
    file.write(raw)
print(sha256(raw).hexdigest())
