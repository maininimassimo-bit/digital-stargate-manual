import ast
import hashlib
import json
import os
from pathlib import Path
src,dst,install = (Path(os.environ[name]) for name in ("DSG_STAGE","DSG_STAGE_NEXT","DSG_STAGE_INSTALL"))
verify=lambda data:hashlib.sha256(data).hexdigest()
raw=(src/"manifest.json").read_bytes()
assert verify(raw)=="cb09898563bd6768e162f84082378b7664db9a442e8c23c4e7208c440e0e982f"
manifest=json.loads(raw)
changes={"emittente_fixture_scm.py", "osserva_permesso.py"}
for item in manifest["files"]:
    member=item["file"]
    content=(src/member).read_bytes()
    assert len(content)==item["bytes"] and verify(content)==item["sha256"]
    if member in changes:
        text=content.decode().replace("\r\n","\n")
        if member=="osserva_permesso.py":
            old='            expires=min(now+5000,envelope["expiresAtMs"])'
            new=('            # Negative fixture only: make CLOSE stale before the transport deadline.\n'
                 '            ttl=1500 if request["action"]=="CLOSE_ORIENTATION_PROBE" else 5000\n'
                 '            expires=min(now+ttl,envelope["expiresAtMs"])')
            assert text.count(old)==1
            text=text.replace(old,new)
        else:
            assert text.count('from vault_dpapi import primitives')==1
            text=text.replace('from vault_dpapi import primitives','from vault_dpapi import primitives, utc_ms')
            old='            require(not stop.wait(5.2), "ZTF_COMBINED_FIXTURE_STOPPED")'
            new=('            expires = json.loads(packet)["body"]["expiresAtMs"]\n'
                 '            remaining = expires - utc_ms()\n'
                 '            require(type(expires) is int and -500 <= remaining <= 1500,\n'
                 '                    "ZTF_COMBINED_FIXTURE_EXPIRY_SCOPE")\n'
                 '            require(not stop.wait(max(remaining + 40, 0) / 1000), "ZTF_COMBINED_FIXTURE_STOPPED")\n'
                 '            require(utc_ms() >= expires, "ZTF_COMBINED_FIXTURE_NOT_EXPIRED")')
            assert text.count(old)==1
            text=text.replace(old,new)
        content=text.encode()
        ast.parse(content)
        item.update(bytes=len(content),sha256=verify(content),origin="fixture-only short close expiry v9")
        (install/member).write_bytes(content)
    (dst/member).write_bytes(content)
new=json.dumps(manifest,ensure_ascii=True,sort_keys=True,separators=(",",":")).encode()
(dst/"manifest.json").write_bytes(new)
(install/"manifest-stage-v9.json").write_bytes(new)
p=install/"Installa-Banco-Qt.ps1"
code=p.read_bytes()
for old,value in [(b"Replica-v8-expiry-",b"Replica-v9-expiry-"),(src.name.encode(),dst.name.encode()),(verify(raw).encode(),verify(new).encode())]:
    assert code.count(old)==1
    code=code.replace(old,value)
p.write_bytes(code)
print(json.dumps(dict(stageSha256=verify(new),installerSha256=verify(code),stageMembers=len(manifest["files"]),
                      changed=sorted(changes))))