from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
from time import monotonic

root = Path(sys.argv[1])
parent = runpy.run_path(str(root/"padre.py"))
wire, digest, OrionPublication = (parent[k] for k in ("wire", "digest", "OrionPublication"))
binding = dict(operation="BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC", request="fixture",
               reservation="61ac2fd7-0591-4ad0-9ba7-7595979dd5ba", field="Orion",
               invocation="Orion-fixture", descriptorSha256="4"*64, nonce="3"*32, session=1)
artifacts = {name: dict(sha256=digest(name.encode()), byteLength=10,
                        objectId="ntfs:"+"0"*16+":"+digest(name.encode())[:32])
             for name in ("gaia", "baseline", "model", "treatment")}
js = r"""
const fs = require("node:fs"), vm = require("node:vm"), crypto = require("node:crypto");
const context = vm.createContext({});
vm.runInContext(fs.readFileSync(process.argv[1],"utf8"),context);
const {binding,artifacts,caseName}=JSON.parse(process.argv[2]);
const sha256=x=>crypto.createHash("sha256").update(x).digest("hex");
const accept=context.MarsZtfComponents.bindOrionPublication(binding,{
  sha256,send:raw=>fs.writeSync(1,(caseName==="oldClaim" ? raw.replace("_CLAIM_V2","_CLAIM_V1") : raw)+"\n")
})(artifacts);
let bytes=[], chunk=Buffer.alloc(1);
while(fs.readSync(0,chunk,0,1,null)===1 && chunk[0]!==10 && bytes.length<4096) bytes.push(chunk[0]);
const proof=Buffer.from(bytes).toString("ascii");
try { fs.writeSync(1,accept(proof)+"\n"); }
catch(error) { fs.writeSync(1,JSON.stringify({error:error.message})+"\n"); }
"""


class Transport:
    def __init__(self, process):
        self.process = process

    def poll(self, timeout):
        return self.process.poll() is None

    def recv_bytes(self, limit):
        raw = self.process.stdout.readline(limit+2)
        if not raw.endswith(b"\n") or len(raw)>limit+1:
            raise ValueError("Malformed witness reply")
        return raw[:-1]

    def send_bytes(self, frame):
        if int(frame[:4], 16) != len(frame)-4:
            raise ValueError("Malformed proof")
        self.process.stdin.write(frame[4:]+b"\n")
        self.process.stdin.flush()


cases = []
for case in ("ordinary", "oldClaim", "claimGaiaDiffers", "heldGaiaDiffers"):
    expected = {key:dict(value) for key,value in artifacts.items()}
    if case == "claimGaiaDiffers":
        expected["gaia"]["sha256"] = "0"*64
    calls = []

    def held(_, pinned):
        calls.append("held")
        actual = dict(pinned["gaia"])
        if case == "heldGaiaDiffers":
            actual["objectId"] = "ntfs:"+"0"*16+":"+"0"*32
        return dict(gaia=actual, treatmentSha256=pinned["treatment"]["sha256"],
                    pixels=9461760, gridSamples=1089)

    envelope = json.dumps(dict(binding=binding, artifacts=artifacts, caseName=case))
    process = subprocess.Popen([sys.argv[2], "-e", js, str(root/"bundle-pjsr.js"), envelope],
                               stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        witness = OrionPublication(Transport(process), binding=binding,
                                   verify_peer=lambda document: document==binding and process.poll() is None,
                                   verify_held=held, deadline=monotonic()+10)
        try:
            witness.accept(expected)
            outcome = "accepted"
        except ValueError as exc:
            outcome = str(exc)
            process.stdin.write(b"{}\n")
            process.stdin.flush()
            assert json.loads(process.stdout.readline())["error"] == "ZTF_ORION_PROOF_DIFFERS"
        assert process.wait(timeout=10)==0
        assert (outcome, len(calls), witness.accepted) == {
            "ordinary":("accepted",1,True), "oldClaim":("ZTF_ORION_CLAIM_DIFFERS",0,False),
            "claimGaiaDiffers":("ZTF_ORION_CLAIM_DIFFERS",0,False),
            "heldGaiaDiffers":("ZTF_ORION_GAIA_CUSTODY_DIFFERS",1,False),
        }[case]
        cases.append(dict(case=case, outcome=outcome, accepted=witness.accepted))
    finally:
        if process.poll() is None:
            process.kill()
            process.wait(timeout=10)
        process.stdin.close()
        process.stdout.close()
print(json.dumps(dict(schema="BKL046_ORION_V2_GAIA_WIRE_FIXTURE", cases=cases, custodyEvidenceSimulated=True,
                      admissionRequested=False, pixInsightStarted=False, scientificClosures=0), indent=2))
