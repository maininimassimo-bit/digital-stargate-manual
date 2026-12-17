import ast
import hashlib
import json
import os
from pathlib import Path
src,dst,install = (Path(os.environ[name]) for name in ("DSG_STAGE","DSG_STAGE_TIMING","DSG_INSTALL_TIMING"))
sha=lambda data:hashlib.sha256(data).hexdigest()
raw=(src/"manifest.json").read_bytes()
assert sha(raw)=="a3221831254015f52a76586a5457390837cf9e6d5c78149b6f6ec597e3e39cad"
manifest=json.loads(raw)
changes={
    "vault_sonda.py":[
        ("read_sealed,blob_sha256,operator_public,verify_token):",
         "read_sealed,blob_sha256,operator_public,verify_token,trace=None):"),
        ("    pending=None\n    lock=Lock()", "    pending=None\n    check_index=0\n    lock=Lock()\n\n    def mark(event):\n        if trace is not None:\n            trace(phase, check_index, event)"),
        ("    def verify_observed():\n", "    def verify_observed():\n        nonlocal check_index\n        check_index+=1\n        mark('verify_enter')\n"),
        ("        pins={path:identity(path)", "        mark('pin_enter')\n        pins={path:identity(path)"),
        ("            result=subprocess.run([str(NODE),str(VERIFIER)]",
         "            mark('node_enter')\n            result=subprocess.run([str(NODE),str(VERIFIER)]"),
        ('        answer=json.loads(result.stdout)\n',
         '        answer=json.loads(result.stdout)\n        mark("node_time_refused" if answer.get("reason")=="ZTF_PROBE_OBSERVER_TIME" else\n             "node_pass" if result.returncode==0 and answer.get("verified") is True else "node_other_refused")\n'),
        ("    def issue(raw):\n        nonlocal pending,phase,fenced",
         "    def issue(raw):\n        nonlocal pending,phase,fenced,check_index"),
        ("            validate(raw)\n            packet=request_observation(bytes(raw))",
         "            check_index=0\n            mark('issue_enter')\n            validate(raw)\n            mark('observer_enter')\n            packet=request_observation(bytes(raw))\n            mark('observer_return')"),
        ("            signature=protect(raw)\n            phase+=1",
         "            signature=protect(raw)\n            mark('issue_pass')\n            phase+=1")
    ],
    "emittente_fixture_scm.py":[
        ("def serve_fixture(nonce, service, data, ready, *, stop):",
         "def serve_fixture(nonce, service, data, ready, *, stop, trace):"),
        ("return bind_vault(**options, verify_token=verify)",
         "return bind_vault(**options, verify_token=verify, trace=trace)")
    ],
    "worker-qt-scm.py":[
        ("from pathlib import Path\n","from pathlib import Path\nfrom time import monotonic_ns\n"),
        ("        def work(stop):\n            def ready():",
         """        def work(stop):
            origin = monotonic_ns()
            timing = []

            def trace(phase, check, event):
                if len(timing) < 48:
                    timing.append([phase, check, event, (monotonic_ns() - origin) // 1_000_000])

            def ready():"""),
        ('result = serve_fixture(nonce, service, attempt["request"], ready, stop=stop)',
         'result = serve_fixture(nonce, service, attempt["request"], ready, stop=stop, trace=trace)'),
        ('outcome="SIGNED", result=result)))','outcome="SIGNED", result=result, timing=timing)))'),
        ('else None)))','else None, timing=timing)))')
    ]
}
for item in manifest["files"]:
    f=item["file"]
    content=(src/f).read_bytes()
    assert len(content)==item["bytes"] and sha(content)==item["sha256"]
    if f in changes:
        text=content.decode().replace("\r\n","\n")
        for before,after in changes[f]:
            assert text.count(before)==1, (f,before,text.count(before))
            text=text.replace(before,after)
        content=text.encode()
        ast.parse(content)
        item.update(bytes=len(content),sha256=sha(content),origin="fixture-only stage timing v6")
        (install/f).write_bytes(content)
    (dst/f).write_bytes(content)
new=json.dumps(manifest,ensure_ascii=True,sort_keys=True,separators=(",",":")).encode()
(dst/"manifest.json").write_bytes(new)
(install/"manifest-stage-v6.json").write_bytes(new)
p=install/"Installa-Banco-Qt.ps1"
code=p.read_bytes()
for old,n in [(b"Replica-v5-",b"Replica-v6-"),(src.name.encode(),dst.name.encode()),(sha(raw).encode(),sha(new).encode())]:
    assert code.count(old)==1
    code=code.replace(old,n)
p.write_bytes(code)
print(json.dumps(dict(stageSha256=sha(new),installerSha256=sha(code),stageMembers=len(manifest["files"]),
                      changed=sorted(changes))))