"""Read back the candidate runtime and run production primitives under a clean environment."""
from hashlib import file_digest,sha256
import json
import os
from pathlib import Path
import stat
import subprocess
import sys

HERE=Path(__file__).parent
STAGE=HERE/"runtime"
REPARSE=stat.FILE_ATTRIBUTE_REPARSE_POINT
registry=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/active.json")
before=registry.read_bytes()


def pin(path):
    with path.open("rb") as file:
        return file_digest(file,"sha256").hexdigest()


manifest=(HERE/"runtime-manifest.json").read_bytes()
row=json.loads(manifest)
expected={item["path"]:(item["bytes"],item["sha256"]) for item in row["files"]}
seen=set()
for folder,names,files in os.walk(STAGE,followlinks=False):
    for name in names+files:
        obj=Path(folder)/name
        info=obj.lstat()
        assert obj.resolve(strict=True)==obj and not info.st_file_attributes&REPARSE
        if name in files:
            assert stat.S_ISREG(info.st_mode) and info.st_nlink==1
            relative=obj.relative_to(STAGE).as_posix()
            assert expected[relative]==(info.st_size,pin(obj))
            seen.add(relative)
assert seen==set(expected) and len(seen)==len(row["files"])
assert all("site-packages" not in name.split("/") and not name.endswith(".pyc") for name in seen)

env={k:v for k,v in os.environ.items() if not k.startswith(("PYTHON","NODE_")) and k.upper()!="PATH"}
env["PATH"]=str(Path(os.environ["SystemRoot"])/"System32")
env["PYTHONHOME"]=str(HERE/"invalid-interpreter-home")
env["PYTHONPATH"]=str(HERE/"shadow-project")
python=STAGE/"python/python.exe"
node=STAGE/"node/node.exe"
python_code=r"""
import _winapi, ctypes, json, socket, ssl, sys
from pathlib import Path
base=Path(sys.executable).parent
assert Path(sys.base_prefix)==base
assert all(Path(x).is_relative_to(base) for x in sys.path)
assert Path(ctypes.__file__).is_relative_to(base)
assert Path(ssl.__file__).is_relative_to(base)
print(json.dumps({"version":sys.version.split()[0],"tls":ssl.OPENSSL_VERSION,"host":socket.gethostname()}))
"""
a=json.loads(subprocess.check_output([str(python),"-I","-S","-B","-c",python_code],cwd=HERE,env=env,timeout=10))
node_code="""
const c=require('node:crypto'),os=require('node:os');
const {privateKey,publicKey}=c.generateKeyPairSync('ed25519');
const nonce=Buffer.from('broker e2e');
if(!c.verify(null,nonce,publicKey,c.sign(null,nonce,privateKey)))process.exit(1);
console.log(JSON.stringify({version:process.versions.node,host:os.hostname(),exe:process.execPath}));
"""
b=json.loads(subprocess.check_output([str(node),"-e",node_code],cwd=HERE,env=env,timeout=10))
assert Path(b["exe"])==node and a["host"].upper()==b["host"].upper()=="DSG-SHARED"
actual=HERE.parent/"BKL046-MARS-PJSR-chiave-servizio-v370/collauda.cjs"
assert pin(actual)=="ba0f46bbbb2b6e443aeb9d05b8117482acd54f3359237eed7fd26ba0f8eb0a27"
dpapi=HERE/"riscontro-dpapi-runtime.json"
subprocess.check_output([str(node),str(actual),str(python),sys.argv[1],str(dpapi)],cwd=HERE,env=env,timeout=25)
d=json.loads(dpapi.read_text(encoding="utf-8"))
assert d["changedCiphertextRejected"] and d["signatureVerified"]
assert registry.read_bytes()==before
report=dict(schema="BKL046_MARS_PJSR_STAGED_RUNTIME_TEST_V1",filesVerified=len(seen),
            bytes=sum(size for size,_ in expected.values()),runtimeManifestSha256=sha256(manifest).hexdigest(),
            pythonVersion=a["version"],nodeVersion=b["version"],pythonStdlibConfinedToStage=True,
            ed25519AndDpapiVerified=True,pinnedPythonSha256=pin(python),pinnedNodeSha256=pin(node),
            windowsServiceTokenTested=False,installed=False,canonicalUnchanged=True,pixInsightStarted=False)
raw=(json.dumps(report,indent=2,sort_keys=True)+"\n").encode()
with (HERE/"riscontro-runtime.json").open("xb") as file:
    file.write(raw)
print(sha256(raw).hexdigest())
