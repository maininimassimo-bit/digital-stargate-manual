import ast
import hashlib
import json
import os
from pathlib import Path
src,dst,install = (Path(os.environ[name]) for name in ("DSG_STAGE","DSG_STAGE_NEXT","DSG_STAGE_INSTALL"))
verify=lambda data:hashlib.sha256(data).hexdigest()
raw=(src/"manifest.json").read_bytes()
assert verify(raw)=="c88762a9d06877674d61d391b1a1d667216cfd20777ec6fc93a65a5c1afb8dbc"
manifest=json.loads(raw)
filename="emittente_fixture_scm.py"
for item in manifest["files"]:
    member=item["file"]
    content=(src/member).read_bytes()
    assert len(content)==item["bytes"] and verify(content)==item["sha256"]
    if member==filename:
        text=content.decode()
        start=text.index("def expire_close_observation(")
        end=text.index("def serve_fixture(",start)
        text=text[:start]+'''def expire_before_second_close_check(trace, stop):
    def delayed(phase, check, event):
        trace(phase, check, event)
        if (phase, check, event) == (1, 2, "verify_enter"):
            trace(phase, check, "fixture_expiry_delay_begin")
            require(not stop.wait(1.54), "ZTF_COMBINED_FIXTURE_STOPPED")
            trace(phase, check, "fixture_expiry_delay_end")
    return delayed


'''+text[end:]
        text=text.replace("from vault_dpapi import primitives, utc_ms","from vault_dpapi import primitives")
        site=('        options["request_observation"] = expire_close_observation(\n'
              '            options["request_observation"], stop, trace)\n'
              '        return bind_vault(**options, verify_token=verify, trace=trace)')
        assert text.count(site)==1
        text=text.replace(site,'        return bind_vault(**options, verify_token=verify,\n'
                               '                          trace=expire_before_second_close_check(trace, stop))')
        content=text.encode()
        ast.parse(content)
        item.update(bytes=len(content),sha256=verify(content),origin="fixture-only deliberate expiry between CLOSE checks v10")
        (install/member).write_bytes(content)
    (dst/member).write_bytes(content)
new=json.dumps(manifest,ensure_ascii=True,sort_keys=True,separators=(",",":")).encode()
(dst/"manifest.json").write_bytes(new)
(install/"manifest-stage-v10.json").write_bytes(new)
p=install/"Installa-Banco-Qt.ps1"
code=p.read_bytes()
for old,value in [(b"Replica-v9-expiry-",b"Replica-v10-expiry-"),(src.name.encode(),dst.name.encode()),(verify(raw).encode(),verify(new).encode())]:
    assert code.count(old)==1
    code=code.replace(old,value)
p.write_bytes(code)
print(json.dumps(dict(stageSha256=verify(new),installerSha256=verify(code),stageMembers=len(manifest["files"]),
                      changed=[filename])))