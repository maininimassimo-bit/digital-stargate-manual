"""Exercise the unified package import and exact independent PJSR START reconstruction."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile
from uuid import uuid4

package=Path(sys.argv[1])
pin=sha256((package/"manifest-scm.json").read_bytes()).hexdigest()
loader=runpy.run_path(str(package/"carica_scm.py"))
with loader["open_package"](package,pin) as count:
    from ammissione import LiveAdmission
    from assembla import assemble
    from avvia_sonda import EXECUTABLE, EXECUTABLE_SHA256, SCRIPT_LEAF
    from conferma import wire
    from custodia_profilo import ProfileCustody
    from dispatcher_sonda import run_service
    from handoff_osservatore import serve_observer_process
    from launcher_orientamento import launch_orientation
    from osservatore_operativo import scoped_live_pin
    from padre_operativo import run_parent
    from preparazione_sonda import observe_preparation
    from profilo_nativo import build_argv
    from ricevuta_orientamento import endpoint_for
    from verifica import FIELDS, OPERATION, STATIC_SHA256

    assert all(callable(func) for func in (run_service,launch_orientation,run_parent,serve_observer_process))
    nonce, reservation = uuid4().hex, str(uuid4())
    token="1"*64
    admitted=dict(operation=OPERATION,reservation=reservation,session=2,originalParentPid=100,
                  activeSha256="a"*64,originalSha256="b"*64)
    claim=dict(action="ACQUIRE",claimSha256="c"*64,sessionNonce=uuid4().hex)
    scope=dict(operation=OPERATION,reservation=reservation,session=2,request="orientation-"+nonce,
               subjectSha256="d"*64)
    with tempfile.TemporaryDirectory(prefix="orientation-unified-start-",dir="O:/") as folder:
        root=Path(folder)
        work=root/reservation
        profile_dir=root/"profile"
        work.mkdir()
        profile_dir.mkdir()
        profile=ProfileCustody(profile_dir,scope,221)
        parent_live=LiveAdmission(scope=scope,admission=admitted,nonce=nonce,endpoints=[endpoint_for(nonce)],
                                  seconds=15,profile=profile,operation=OPERATION,token=token).launch_pin()
        observer_live=scoped_live_pin(scope,admitted,nonce,token,15)
        assert parent_live==observer_live and parent_live["endpoint"]!=endpoint_for(nonce)
        script,digest=assemble(scope=scope,nonce=nonce,live_pin=parent_live,native_profile=profile.startup_pin())
        script_path=work/SCRIPT_LEAF
        script_path.write_bytes(script)
        expected=dict(admitted,action="START_ORIENTATION_PROBE",scriptSha256=digest,profileSlot=221,
                      argvSha256=sha256(wire(build_argv(EXECUTABLE,script_path,221))).hexdigest(),
                      claimSha256=claim["claimSha256"])
        config=dict(subjectSha256=scope["subjectSha256"],
                    installed=dict(pixInsightSha256=EXECUTABLE_SHA256,frozenInputsSha256=STATIC_SHA256))
        with observe_preparation(work=work,read_live=lambda:admitted,admitted=admitted,claim=claim,
                                 scope=scope,nonce=nonce,profile_directory=profile_dir,profile_slot=221,
                                 configuration=config,seconds=15,live_pin=observer_live) as confirm:
            assert confirm()==expected==confirm()
        wrong=dict(observer_live,endpoint=endpoint_for(nonce))
        try:
            with observe_preparation(work=work,read_live=lambda:admitted,admitted=admitted,claim=claim,
                                     scope=scope,nonce=nonce,profile_directory=profile_dir,profile_slot=221,
                                     configuration=config,seconds=15,live_pin=wrong):
                raise AssertionError("Receipt endpoint accepted for live admission")
        except ValueError as exc:
            assert str(exc)=="ZTF_ORIENTATION_ASSEMBLY_SCOPE"

print(json.dumps(dict(packageSha256=pin,files=count,rolesLoaded=4,exactNativeStartReconstruction=True,
                      receiptEndpointRefused=True,frozenFields=list(FIELDS),fixtureAdmission=True,
                      canonicalRegistryRead=False,productionAdmission=False,pixInsightStarted=False),indent=2))
