"""R4-side subprocess bridge for the pinned BKL-051 authority implementation."""
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess

PIN = re.compile(r"[a-f0-9]{64}")
NODE_BOOTSTRAP = r"""
const fs=require('node:fs');
const raw=fs.readFileSync(0);
if(raw.length>130000)throw Error('R4_BOUND_AUTHORITY_OVERSIZE');
const packet=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(raw));
const sources=packet.sources;
const builtin=new Set(['node:crypto','node:fs','node:path']);
const loaded=new Map();
function read(name) {
    if(loaded.has(name))return loaded.get(name);
    if(!Object.hasOwn(sources,name))throw Error('R4_BOUND_AUTHORITY_MODULE');
    const mod={exports:{}};
    const only=id=>builtin.has(id)?require(id):id==='./authority.cjs'?read('authority'):throwDenied();
    function throwDenied(){throw Error('R4_BOUND_AUTHORITY_IMPORT');}
    new Function('module','exports','require',sources[name])(mod,mod.exports,only);
    loaded.set(name,mod.exports);
    return mod.exports;
}
const policy=read('installedPolicy').makeInstalledReleasePolicy({
    descriptor:packet.descriptor,trustedTrustSha256:packet.trustPin,readGuardianBinding:()=>packet.live,
});
const normalize=p=>require('node:path').win32.normalize(p).toLowerCase();
if(normalize(policy.execution)!==normalize(packet.execution)||policy.operation!==packet.live.operation)
    throw Error('R4_BOUND_AUTHORITY_SCOPE');
if(packet.mode==='preflight'){
    const expiresAtMs=policy.preflight();
    process.stdout.write(JSON.stringify({expiresAtMs,status:'AUTHORIZED'}));
}else if(packet.mode==='bind'){
    policy.bind();
    process.stdout.write(JSON.stringify({status:'BOUND'}));
}else if(packet.mode==='verify'){
    const expiresAtMs=policy.verify({operation:packet.live.operation,reservation:packet.live.reservation,
        grantSha256:packet.grant});
    process.stdout.write(JSON.stringify({expiresAtMs,status:'AUTHORIZED'}));
}else throw Error('R4_BOUND_AUTHORITY_MODE');
"""


class AuthorityBridge:
    def __init__(self, *, node, node_pin, files, descriptor, trust_pin, execution, custody):
        if not PIN.fullmatch(node_pin) or not PIN.fullmatch(trust_pin):
            raise ValueError("R4_BOUND_AUTHORITY_PIN")
        if set(files) != {"authority", "installedPolicy"}:
            raise ValueError("R4_BOUND_AUTHORITY_SOURCES")
        self.node = Path(node)
        self.node_pin = node_pin
        self.descriptor = descriptor
        self.trust_pin = trust_pin
        self.execution = str(execution)
        self.custody = custody
        self.sources = {}
        with ExitStack() as stack:
            for name, ref in files.items():
                if set(ref) != {"path", "sha256"} or not PIN.fullmatch(ref["sha256"]):
                    raise ValueError("R4_BOUND_AUTHORITY_SOURCE")
                stream = custody["obtain"](Path(ref["path"]), False, stack)
                raw = stream.read(48_001)
                if len(raw) > 48_000 or sha256(raw).hexdigest() != ref["sha256"]:
                    raise ValueError("R4_BOUND_AUTHORITY_SOURCE_PIN")
                self.sources[name] = raw.decode("utf-8", errors="strict")

    def invoke(self, mode, live, grant=None):
        packet = json.dumps({
            "mode":mode,"sources":self.sources,"descriptor":self.descriptor,
            "trustPin":self.trust_pin,"execution":self.execution,"live":live,"grant":grant,
        }, ensure_ascii=True, separators=(",",":")).encode()
        with ExitStack() as stack:
            stream = self.custody["obtain"](self.node, False, stack)
            digest = sha256()
            for chunk in iter(lambda:stream.read(1_048_576),b""):
                digest.update(chunk)
            if digest.hexdigest() != self.node_pin:
                raise ValueError("R4_BOUND_AUTHORITY_RUNTIME_PIN")
            result = subprocess.run(
                [str(self.node), "--no-warnings", "-e", NODE_BOOTSTRAP],
                input=packet,capture_output=True,timeout=12,check=False,
                creationflags=subprocess.CREATE_NO_WINDOW,
                env={"SystemRoot":os.environ["SystemRoot"]},
            )
        if result.returncode or not 1 <= len(result.stdout) <= 1024:
            raise ValueError("R4_BOUND_AUTHORITY_REFUSED")
        answer=json.loads(result.stdout)
        if mode=="bind" and answer=={"status":"BOUND"}:
            return None
        if mode in {"verify","preflight"} and set(answer)=={"status","expiresAtMs"} and (
                answer["status"]=="AUTHORIZED" and type(answer["expiresAtMs"]) is int):
            return answer["expiresAtMs"]
        raise ValueError("R4_BOUND_AUTHORITY_RESPONSE")
