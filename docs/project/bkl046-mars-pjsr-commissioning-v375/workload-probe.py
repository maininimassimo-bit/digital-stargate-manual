"""Single-run, no-admission Windows service commissioning workload."""
from hashlib import file_digest,sha256
import json
import os
from pathlib import Path
import stat
import subprocess
import sys

HERE=Path(__file__).parent
STATE=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state")
CONTROL=Path("C:/Program Files/DSG-MARS-PJSR-1719-Control")
NODE_PIN="b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484"
KEY_MODULE_PIN="04d33f601d24e17d3e490d7502c03acb5e30d6489b31f581ba0439c5342802c5"
SERVICE_SID="S-1-5-80-623455025-3015614041-2324537614-2483259741-915180139"


def need(ok,error):
    if not ok:
        raise ValueError(error)


def pinned(path,wanted,limit):
    with path.open("rb") as file:
        need(file_digest(file,"sha256").hexdigest()==wanted,"PJSR_PROBE_PIN")
        need(file.tell()<=limit,"PJSR_PROBE_LIMIT")


def load_access(root):
    file=root/"service/r4_access.py"
    raw=file.read_bytes()
    need(sha256(raw).hexdigest()=="541106cff25051bff0ccc446f462f176d72a1e797633174cc3d32fc4a8f84124","PJSR_PROBE_ACCESS_MODULE")
    namespace={}
    exec(compile(raw,str(file),"exec"),namespace)
    return namespace

def exercise_crypto(root,sid,node):
    module=root/"BKL046-MARS-PJSR-chiave-servizio-v370/chiave.cjs"
    pinned(module,KEY_MODULE_PIN,32768)
    code="""
const c=require('node:crypto');
const {bindKeyCustody}=require(process.argv[1]);
const {privateKey,publicKey}=c.generateKeyPairSync('ed25519');
const h=b=>c.createHash('sha256').update(b).digest('hex');
const trust=bindKeyCustody({python:process.argv[2],sid:process.argv[3],
    publicKeySha256:h(publicKey.export({format:'der',type:'spki'}))});
const ciphertext=trust.seal(privateKey), message=Buffer.from('broker commissioning');
const recovered=trust.open(ciphertext,h(ciphertext));
const passed=c.verify(null,message,publicKey,c.sign(null,message,recovered));
process.stdout.write(JSON.stringify({version:process.versions.node,dpapi:passed}));
"""
    env={k:v for k,v in os.environ.items() if not k.upper().startswith(("NODE_","PYTHON")) and k.upper()!="PATH"}
    env["PATH"]=str(Path(os.environ["SystemRoot"])/"System32")
    result=subprocess.run([str(node),"-e",code,str(module),sys.executable,sid],check=True,
                          capture_output=True,timeout=8,env=env,cwd=root,creationflags=subprocess.CREATE_NO_WINDOW)
    data=json.loads(result.stdout)
    need(data["dpapi"] is True,"PJSR_PROBE_DPAPI")
    return data


def prepare(control,service_sid,policy_pin):
    need(HERE.resolve()==CONTROL/"service" and control==CONTROL and service_sid==SERVICE_SID,"PJSR_PROBE_SCOPE")
    cfg=control/"worker-config.json"
    pinned(cfg,policy_pin,8192)
    raw=cfg.read_bytes()
    need(sha256(raw).hexdigest()==policy_pin,"PJSR_PROBE_POLICY_PIN")
    body=json.loads(raw)
    need(set(body)=={"schema","serviceSid","registryIdentity"} and body["schema"]=="BKL046_MARS_PJSR_PROBE_POLICY_V1" and
         body["serviceSid"]==service_sid,"PJSR_PROBE_POLICY")
    node=control/"runtime/node/node.exe"
    pinned(node,NODE_PIN,100000000)
    access=load_access(control)
    access["verify_service_token"](service_sid)
    def run(stop):
        crypto=exercise_crypto(control,service_sid,node)
        state=access["read_state"](body["registryIdentity"])
        matrix=access["probe_matrix"]()
        denied=access["writes_denied"](matrix)
        record={"schema":"BKL046_MARS_PJSR_SERVICE_COMMISSIONING_V1","runtime":crypto,
                "r4ReadOnly":state,"r4WriteProbes":matrix,"allR4WritesDenied":denied,"serviceSession":0,"canonicallyAdmitted":False,"pixInsightStarted":False}
        path=control/"probe-output/probe-result.json"
        with path.open("xb") as file:
            file.write((json.dumps(record,sort_keys=True)+"\n").encode())
            file.flush()
            os.fsync(file.fileno())
        need(denied,"PJSR_PROBE_R4_NOT_READ_ONLY")
        stop.set()
    return run
