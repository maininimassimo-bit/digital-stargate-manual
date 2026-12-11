"""Run verify-only against the sealed package, real capacity and fixture approvals."""
from base64 import b64decode, b64encode
from hashlib import sha256
import json
import os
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
    from ingresso_interattivo import _ordinary_logon, run_role, worker_node, verify_service_can_start
    from preflight_autorita import installed_pins
    from vault_dpapi import NODE
    from identita_emittente import _opened,SERVICE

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
        consumed=root/"consumed"
        consumed.mkdir()
        from fonte_r4 import identity
        launcher_sha=sha256((package/"avvia_interattivo.py").read_bytes()).hexdigest()
        settings=dict(schema="ZTF_ORIENTATION_SCM_PLAN_V1",configuration=cfg,workBase=str(root),
            consumptionIdentity=identity(consumed,directory=True),blobSha256="b"*64,seconds=25,interactiveLauncherSha256=launcher_sha,
            interactivePlanSha256=sha256(plan).hexdigest(),logonSid=_ordinary_logon(),
            observerPublic=b64encode(public).decode("ascii"),observerSha256=sha256(public).hexdigest(),
            bridgeSha256=sha256(bridge.read_bytes()).hexdigest())
        def should_not_spawn(_):
            raise AssertionError("Preflight tried to spawn a role")
        def verify(role="verify", **changes):
            exact=wire(settings)
            args=dict(package=package,manifest_pin=pin,launcher_pin=launcher_sha,service_plan=exact,
                service_plan_pin=sha256(exact).hexdigest(),interactive_plan=plan,trust_pin=cfg["trustSha256"],
                image_pin="c"*64,self_command=should_not_spawn,verify_custody=confirm)
            args.update(changes)
            return run_role(role,**args)
        result=verify()
        assert result==dict(authorityVerified=True,capacityVerified=True,admissionRequested=False)
        cases=dict(verified=result,wrongTrust=reject("ZTF_INTERACTIVE_BINDING",lambda:verify(trust_pin="0"*64)),
                   alteredInteractivePlan=reject("ZTF_INTERACTIVE_PLAN_PIN",lambda:verify(interactive_plan=plan+b" ")),
                   wrongServicePlan=reject("ZTF_INTERACTIVE_PLAN_PIN",lambda:verify(service_plan_pin="0"*64)))
        cases["wrongLauncher"]=reject("ZTF_INTERACTIVE_BINDING",lambda:verify(launcher_pin="0"*64))
        saved=settings.copy()
        for field in ("consumptionIdentity","blobSha256","seconds","interactiveLauncherSha256"):
            del settings[field]
            cases["missing-"+field]=reject("ZTF_SCM_PLAN_FORMAT",verify)
            settings.clear()
            settings.update(saved)
        def can_query_but_not_start():
            with _opened(SERVICE) as handle:
                assert handle
            try:
                verify_service_can_start("0"*64)
            except OSError as exc:
                assert exc.winerror==5,str(exc)
                return exc.winerror
            raise AssertionError("This ordinary token unexpectedly has SERVICE_START")
        cases["serviceQueryAllowedStartDenied"]=can_query_but_not_start()
        try:
            verify(role="controller")
        except OSError as exc:
            assert exc.winerror==5 and not list(claims.iterdir()),str(exc)
            cases["controllerRefusedBeforeObserverOrClaim"]=True
        else:
            raise AssertionError("Controller proceeded without SERVICE_START")
        old=os.environ.get("NODE_OPTIONS")
        os.environ["NODE_OPTIONS"]="--require C:\\fixture\\never-load-this.cjs"
        try:
            from permessi_sonda import ProbeAuthority
            with worker_node(bridge) as proc:
                proof=ProbeAuthority(proc,cfg,read_live=None,read_prepared=None,read_close=None,
                                    read_exit=None,fetch_packet=None)
                assert proof.shutdown() and proc.wait(timeout=5)==0 and not proc.stderr.read()
            from controllo_custodito import hold_controller
            from preflight_autorita import PACKETS
            from vault_dpapi import NODE_PIN
            assets=dict(launcherSha256=package/"manifest-scm.json",pixInsightSha256=EXECUTABLE,
                        r4ManifestSha256=R4/"MANIFEST-R4.json",frozenInputsSha256=package/"probe/piano-statico.json")
            with hold_controller(package_root=package,manifest_name="manifest-scm.json",manifest_sha256=pin,
                schema="ZTF_ORIENTATION_SCM_PACKAGE_V1",required_members=("probe/ingresso_interattivo.py",),
                node=NODE,node_sha256=NODE_PIN,assets=assets,packets={name:b64decode(cfg[name]) for name in PACKETS},
                trust_sha256=cfg["trustSha256"],claim_directory=claims,claim_identity=cfg["claimIdentity"]) as (controller,_):
                assert controller.preflight()
            cases["nodeClaimOptionsIgnored"]=True
        finally:
            if old is None:
                del os.environ["NODE_OPTIONS"]
            else:
                os.environ["NODE_OPTIONS"]=old
        cases["nodeParentOptionsIgnored"]=True
        assert not list(claims.iterdir())
        available=read_capacity(root,R4)
    assert confirm()
print(json.dumps(dict(package=pin,files=count,results=cases,availableBytes=available,fixtures=True,
                      serviceStarted=False,pixInsightStarted=False),indent=2))
