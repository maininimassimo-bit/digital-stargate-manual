"""Run verify-only against the sealed package, real capacity and fixture approvals."""
from base64 import b64decode, b64encode
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

package=Path(sys.argv[1])
bridge=package/"probe/ponte-sonda.cjs"
reference=Path("O:/BKL046-MARS-ZTF-V9-Orientation-Plan-Bridge-20261207/probe")
pin=sha256((package/"manifest-scm.json").read_bytes()).hexdigest()
loader=runpy.run_path(str(package/"carica_scm.py"))
with loader["open_package"](package,pin,expose_guard=True) as (count,confirm):
    from avvia_sonda import EXECUTABLE
    from capacita_interattiva import read_capacity
    from conferma import wire
    from controller_dispatch import R4
    from ingresso_interattivo import _ordinary_logon, run_role
    from preflight_autorita import installed_pins
    from vault_dpapi import NODE

    def node(*args):
        return subprocess.run([str(NODE),*map(str,args)],input=b"",capture_output=True,check=True,timeout=10).stdout

    def reject(expected,action):
        try:
            action()
        except ValueError as exc:
            assert str(exc)==expected,str(exc)
        else:
            raise AssertionError(expected)
        return expected

    with tempfile.TemporaryDirectory(prefix="orientation-interactive-preflight-",dir="O:/") as folder:
        root=Path(folder)
        profile,claims=(root/name for name in ("profile","claims"))
        for path in (profile,claims):
            path.mkdir()
        pins=root/"pins.json"
        pins.write_text(json.dumps(installed_pins(dict(launcherSha256=package/"manifest-scm.json",
            pixInsightSha256=EXECUTABLE,r4ManifestSha256=R4/"MANIFEST-R4.json",
            frozenInputsSha256=package/"probe/piano-statico.json"))),encoding="ascii")
        cfg=json.loads(node(reference/"firma-fixture.cjs",pins))["config"]
        cfg.update(claimDirectory=str(claims),claimIdentity=node("-e",
            "console.log(require(process.argv[1]).directoryIdentity(process.argv[2]))",
            package/"probe/consumo-sonda.cjs",claims).decode().strip())
        public=node("-e",'const c=require("node:crypto");process.stdout.write(c.generateKeyPairSync("ed25519").publicKey.export({format:"der",type:"spki"}))')
        plan=wire(dict(schema="ZTF_ORIENTATION_INTERACTIVE_PLAN_V1",profileDirectory=str(profile),
            profileSlot=221,title="Witness",windowClass=None,maxArcsec=.05,seconds=15,
            observerBlob="C:/fixture/never-read.dpapi",observerBlobSha256="a"*64))
        settings=dict(schema="ZTF_ORIENTATION_SCM_PLAN_V1",configuration=cfg,workBase=str(root),
            interactivePlanSha256=sha256(plan).hexdigest(),logonSid=_ordinary_logon(),
            observerPublic=b64encode(public).decode("ascii"),observerSha256=sha256(public).hexdigest(),
            bridgeSha256=sha256(bridge.read_bytes()).hexdigest())
        def should_not_spawn(_):
            raise AssertionError("Preflight tried to spawn a role")
        def verify(**changes):
            exact=wire(settings)
            args=dict(package=package,manifest_pin=pin,launcher_pin="b"*64,service_plan=exact,
                service_plan_pin=sha256(exact).hexdigest(),interactive_plan=plan,trust_pin=cfg["trustSha256"],
                image_pin="c"*64,self_command=should_not_spawn,verify_custody=confirm)
            args.update(changes)
            return run_role("verify",**args)
        result=verify()
        assert result==dict(authorityVerified=True,capacityVerified=True,admissionRequested=False)
        cases=dict(verified=result,wrongTrust=reject("ZTF_INTERACTIVE_BINDING",lambda:verify(trust_pin="0"*64)),
                   alteredInteractivePlan=reject("ZTF_INTERACTIVE_PLAN_PIN",lambda:verify(interactive_plan=plan+b" ")),
                   wrongServicePlan=reject("ZTF_INTERACTIVE_PLAN_PIN",lambda:verify(service_plan_pin="0"*64)))
        assert not list(claims.iterdir())
        available=read_capacity(root,R4)
    assert confirm()
print(json.dumps(dict(package=pin,files=count,results=cases,availableBytes=available,fixtures=True,
                      serviceStarted=False,pixInsightStarted=False),indent=2))
