"""Verify the frozen canonical subject against the actual bridge using only fixture keys."""
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

root=Path(__file__).parent
package=Path("O:/BKL046-MARS-ZTF-V9-Vincolo-Interattivo-SCM-20261208-r3")
fixture=Path("O:/BKL046-MARS-ZTF-V9-Orientation-Plan-Bridge-20261207/probe/firma-fixture.cjs")
manifest="4b6b3eeafd3c3e2cac1c53b06a55f2e1b7148cc3550e5c120eb45813640a8e62"
loader=runpy.run_path(str(package/"carica_scm.py"))
with loader["open_package"](package,manifest) as count:
    from preflight_autorita import verify_signed_configuration
    from vault_dpapi import NODE
    subject=(root/"finali/subject.json").read_bytes()
    expected=sha256(subject).hexdigest()
    pins={key:value for key,value in json.loads(subject).items() if key.endswith("Sha256")}

    def node(*args):
        return subprocess.run([str(NODE),*map(str,args)],input=b"",capture_output=True,check=True,timeout=10).stdout

    with tempfile.TemporaryDirectory(prefix="orientation-r3-attestation-",dir="O:/") as folder:
        scratch=Path(folder)
        pins_path=scratch/"installed.json"
        pins_path.write_text(json.dumps(pins),encoding="ascii")
        cfg=json.loads(node(fixture,pins_path))["config"]
        assert b64decode(cfg["subjectRaw"],validate=True)==subject and cfg["subjectSha256"]==expected
        cfg.update(claimDirectory=str(scratch),claimIdentity=node("-e",
            "console.log(require(process.argv[1]).directoryIdentity(process.argv[2]))",
            package/"probe/consumo-sonda.cjs",scratch).decode().strip())
        assert verify_signed_configuration(NODE,package/"probe/ponte-sonda.cjs",cfg)
        assert not list(scratch.glob("*-r4.json"))
        assert set(scratch.iterdir())=={pins_path}
print(json.dumps(dict(subjectSha256=expected,bytesMatchActualVerifier=True,fixtureSignatures=True,
                      claimConsumed=False,operationalTrustUsed=False,admissionRequested=False,
                      pixInsightStarted=False),indent=2))
