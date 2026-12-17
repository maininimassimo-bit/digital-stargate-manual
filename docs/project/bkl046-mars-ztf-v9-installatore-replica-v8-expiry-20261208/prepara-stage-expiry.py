import ast
import hashlib
import json
import os
from pathlib import Path
src,dst,install = (Path(os.environ[name]) for name in ("DSG_STAGE","DSG_STAGE_NEXT","DSG_STAGE_INSTALL"))
verify=lambda data:hashlib.sha256(data).hexdigest()
raw=(src/"manifest.json").read_bytes()
assert verify(raw)=="1a5caa3cd120789d4309a302bacf2ebcb47d03cb02d3a062544341febd999b18"
manifest=json.loads(raw)
filename="emittente_fixture_scm.py"
for item in manifest["files"]:
    member=item["file"]
    content=(src/member).read_bytes()
    assert len(content)==item["bytes"] and verify(content)==item["sha256"]
    if member==filename:
        text=content.decode()
        mark="def serve_fixture("
        assert text.count(mark)==1
        helper='''def expire_close_observation(observe, stop, trace):
    def delayed(raw):
        packet = observe(raw)
        if json.loads(raw)["request"]["action"] == "CLOSE_ORIENTATION_PROBE":
            trace(1, 0, "fixture_expiry_delay_begin")
            require(not stop.wait(5.2), "ZTF_COMBINED_FIXTURE_STOPPED")
            trace(1, 0, "fixture_expiry_delay_end")
        return packet
    return delayed


'''
        text=text.replace(mark,helper+mark)
        site="        return bind_vault(**options, verify_token=verify, trace=trace)"
        assert text.count(site)==1
        text=text.replace(site,"        options[\"request_observation\"] = expire_close_observation(\n"
                               "            options[\"request_observation\"], stop, trace)\n"+site)
        content=text.encode()
        ast.parse(content)
        item.update(bytes=len(content),sha256=verify(content),origin="fixture-only deliberate close expiry v8")
        (install/member).write_bytes(content)
    (dst/member).write_bytes(content)
new=json.dumps(manifest,ensure_ascii=True,sort_keys=True,separators=(",",":")).encode()
(dst/"manifest.json").write_bytes(new)
(install/"manifest-stage-v8.json").write_bytes(new)
p=install/"Installa-Banco-Qt.ps1"
code=p.read_bytes()
for old,value in [(b"Replica-v7-",b"Replica-v8-expiry-"),(src.name.encode(),dst.name.encode()),(verify(raw).encode(),verify(new).encode())]:
    assert code.count(old)==1
    code=code.replace(old,value)
p.write_bytes(code)
print(json.dumps(dict(stageSha256=verify(new),installerSha256=verify(code),stageMembers=len(manifest["files"]),
                      changed=[filename])))