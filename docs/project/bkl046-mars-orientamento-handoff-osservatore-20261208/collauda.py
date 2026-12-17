"""Bind a real signed fixture claim to an actual guardian reservation in a replica."""
from base64 import b64decode
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

here = Path(__file__).parent
repo = here.parent
package = Path("O:/BKL046-MARS-ZTF-V9-Orientation-Plan-Bridge-20261207")
probe = package / "probe"
sys.path[:0] = [str(here), str(repo / "BKL046-MARS-ZTF-V9-Consegna-SCM-20261208"), str(repo / "BKL046-MARS-ZTF-V9-Caricatore-SCM-20261208"), str(repo / "BKL046-MARS-ZTF-V9-Ingresso-SCM-20261208"),
                str(repo / "BKL046-MARS-ZTF-V9-Emittente-Sonda-20261208"), str(repo / "BKL046-MARS-ZTF-V9-Controllo-Custodito-20261208"), str(repo / "BKL046-MARS-ZTF-V9-Custodia-Launcher-20261208"),
                str(repo / "BKL046-MARS-ZTF-V9-Preflight-Autorita-20261208"), str(probe)]

from applicazione import observe_spawn
from handoff_osservatore import ObserverControl, _receive, _send, READY, SCHEMA
from base64 import b64encode
from consegna_scm import publish_pending,read_pending,service_endpoints
from dispatcher_sonda import _run_attempt, join_before_consumption, run_service, workload
from preflight_autorita import verify_signed_configuration
from threading import Event
from controllo_custodito import hold_controller
from ingresso_servizio import bind_request, consume_once, SERVICE_SCHEMA
from conferma import wire
from uuid import uuid4
from fonte_r4 import ReadAuthority, identity
from permessi_sonda import ProbeAuthority
from preflight_autorita import PACKETS, installed_pins
from rilascio import read_reply
from verifica import OPERATION

node = Path("C:/Program Files/DSG-MARS-v12-Signer/node.exe")
node_pin = "b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484"
r4 = Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1")
r4_pin = "d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335"
package_pin = "ee2792a831a099b284217baa3d0d9a1f354ae7805142e6010bf7cec02dcd4eea"
assets = dict(launcherSha256=package / "manifest.json",
              pixInsightSha256=Path("C:/Program Files/PixInsight/bin/PixInsight.exe"),
              r4ManifestSha256=r4 / "MANIFEST-R4.json",
              frozenInputsSha256=probe / "piano-statico.json")
guardian_code = """
from hashlib import sha256
from pathlib import Path
import runpy,sys
source,pin,state,operation=sys.argv[1:]
source,state=Path(source),Path(state)
assert source.parent==state.parent and source.name=="coordinator.py"
assert state.parent.name.startswith("orientation-held-controller-") and state.parent.parent==Path("O:/")
assert sha256(source.read_bytes()).hexdigest()==pin
r4=runpy.run_path(str(source))
raise SystemExit(r4["serve"]("BKL-046",operation,state,r4["scan_pixinsight"]))
"""
witness_code = """
import sys
print('{"status":"WITNESS"}',flush=True)
assert sys.stdin.readline()=="exit\\n"
"""


@contextmanager
def worker(args):
    with subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE) as process:
        try:
            yield process
        finally:
            process.stdin.close()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=10)


def send(process, body):
    process.stdin.write(json.dumps(body).encode("ascii") + b"\n")
    process.stdin.flush()


def reject(reason, call):
    try:
        call()
    except ValueError as exc:
        assert str(exc) == reason, str(exc)
    else:
        raise AssertionError(reason)
    return reason


def run(*argv):
    return subprocess.run(argv, input=b"", capture_output=True, check=True, timeout=10).stdout


def execute():
    raw = (r4 / "coordinator.py").read_bytes()
    assert sha256(raw).hexdigest() == r4_pin
    argv = [sys.executable, "-I", "-S", "-B", "-c"]
    with tempfile.TemporaryDirectory(prefix="orientation-held-controller-", dir="O:/") as folder:
        scratch = Path(folder)
        source = scratch / "coordinator.py"
        source.write_bytes(raw)
        state, claims = scratch / "state", scratch / "claims"
        state.mkdir()
        claims.mkdir()
        pins = scratch / "pins.json"
        pins.write_text(json.dumps(installed_pins(assets)), encoding="ascii")
        fixture = json.loads(run(str(node), str(probe / "firma-fixture.cjs"), str(pins)))
        packets = {key: b64decode(fixture["config"][key], validate=True) for key in PACKETS}
        identity_raw = run(str(node), "-e",
                           "console.log(require(process.argv[1]).directoryIdentity(process.argv[2]))",
                           str(probe / "consumo-sonda.cjs"), str(claims))
        common = dict(package_root=package, manifest_name="manifest.json", manifest_sha256=package_pin,
                      schema="BKL046_ZTF_ORIENTATION_PLAN_BRIDGE_REPLICA_V1",
                      required_members=("probe/controlla_sonda.py", "probe/avvia_sonda.py"),
                      node=node, node_sha256=node_pin, assets=assets,
                      trust_sha256=sha256(packets["trustRaw"]).hexdigest(),
                      claim_directory=claims, claim_identity=identity_raw.decode().strip())
        results = {}

        def invalid():
            with hold_controller(**common, packets=dict(packets, rqRaw=b64decode(fixture["foreignRq"]))):
                raise AssertionError("Invalid RQ accepted")

        results["wrongRq"] = reject("ZTF_PROBE_AUTH_RQ", invalid)
        assert not list(claims.iterdir()) and not list(state.iterdir())
        with hold_controller(**common, packets=packets) as (controller, config):
            assert not list(claims.iterdir()) and controller.preflight()
            claim = controller.acquire()
            assert len(list(claims.iterdir())) == 1
            results["duplicateAcquire"] = reject("ZTF_ORIENTATION_CONTROLLER_CLAIM_REPLAY", controller.acquire)
            with worker(argv + [guardian_code, str(source), r4_pin, str(state), OPERATION]) as guardian:
                admitted = read_reply(guardian.stdout, 15)
                assert admitted["status"] == "LEASE_READY"
                lease = admitted["reservation"]
                with worker(argv + [witness_code]) as witness:
                    assert read_reply(witness.stdout, 5) == {"status": "WITNESS"}
                    guard = observe_spawn(guardian)
                    original = observe_spawn(witness)
                    try:
                        send(guardian, dict(command="BIND_ORIGINAL", pid=witness.pid,
                                            creationFiletime=str(original.creation)))
                        assert read_reply(guardian.stdout, 5)["status"] == "ORIGINAL_BOUND"
                        leaves = ("active.json", f"{lease}-acquired.json", f"{lease}-original.json")
                        record_pins = {name: sha256((state / name).read_bytes()).hexdigest() for name in leaves}
                        authority = ReadAuthority(state, directory_id=identity(state, directory=True),
                                                  reservation=lease, original=original, guardian=guard,
                                                  caller_pid=os.getpid(), record_pins=record_pins, operation=OPERATION)
                        results["wrongClaim"] = reject("ZTF_ORIENTATION_CONTROLLER_CLAIM_SCOPE",
                            lambda: controller.bind(authority, dict(claim, claimSha256="0"*64)))
                        assert controller.bind(authority, claim) and len(list(claims.iterdir())) == 2
                        with worker([str(node), str(probe / "ponte-sonda.cjs")]) as peer:
                            joined = ProbeAuthority(peer, config, read_live=authority.read, read_prepared=None,
                                                    read_close=None, read_exit=None, fetch_packet=None)
                            assert joined.join(claim) and joined.shutdown()
                            assert peer.wait(timeout=5) == 0 and not peer.stderr.read()
                        durable = json.loads((claims / (claim["sessionNonce"]+"-r4.json")).read_bytes())
                        assert durable["reservation"] == lease and durable["originalParentPid"] == witness.pid
                        results["independentJoin"] = True
                        work_base, used = scratch/"work", scratch/"used"
                        work_base.mkdir()
                        used.mkdir()
                        work=work_base/lease
                        work.mkdir()
                        with worker(argv + [witness_code]) as observer:
                            assert read_reply(observer.stdout,5)=={"status":"WITNESS"}
                            independently_observed=observe_spawn(observer)
                            try:
                                handoff=dict(schema="ZTF_R4_PARENT_HANDOFF_V1", admission=authority.read(),
                                    guardianPid=guard.pid,guardianCreationFiletime=str(guard.creation),
                                    guardianSession=guard.session,callerPid=os.getpid(),recordPins=record_pins,
                                    registryDirectoryIdentity=list(authority.directory_id),workRoot=work.as_posix(),
                                    sessionNonce=claim["sessionNonce"],claimSha256=claim["claimSha256"])
                                grant=sha256(packets["ownerRaw"]).hexdigest()
                                subject=config["subjectSha256"]
                                def endpoint():
                                    return r"\\.\pipe\BKL046-MARS-PIPE-"+uuid4().hex

                                request=dict(schema=SERVICE_SCHEMA,handoff=handoff,parentCreation=original.creation,
                                    observer=dict(pid=independently_observed.pid,creation=independently_observed.creation,
                                                  session=independently_observed.session),
                                    observerAddress=endpoint(),issuerAddress=endpoint(),
                                    subjectSha256=subject,grantSha256=grant,logonSid="S-1-5-5-0-12345")
                                request_raw=wire(request)
                                args=dict(state=state,work_base=work_base,subject_sha256=subject,grant_sha256=grant)
                                def trial(value):
                                    with bind_request(wire(value),**args):
                                        pass

                                results["wrongGrant"]=reject("ZTF_ISSUER_REQUEST_SCOPE",
                                    lambda:trial(dict(request,grantSha256="0"*64)))
                                results["aliasedPeer"]=reject("ZTF_ISSUER_REQUEST_OBSERVER",
                                    lambda:trial(dict(request,observer=dict(request["observer"],pid=original.pid))))
                                results["wrongParentBirth"]=reject("ZTF_R4_PROCESS_IDENTITY",
                                    lambda:trial(dict(request,parentCreation=original.creation+1)))
                                results["alteredRecord"]=reject("ZTF_R4_RECORD_PIN",
                                    lambda:trial(dict(request,handoff=dict(handoff,recordPins=dict(record_pins,**{"active.json":"0"*64})))))
                                assert not list(used.iterdir())
                                with bind_request(request_raw,**args) as (issuer, live, locked_claim, peer, _):
                                    assert issuer.read()==authority.read() and locked_claim==claim
                                    assert peer.pid==observer.pid and peer.session==original.session
                                    def mark():
                                        consume_once(used, identity(used,directory=True), raw=request_raw,
                                                     admitted=live,claim=locked_claim,grant_sha256=grant)
                                    mark()
                                    assert len(list(used.iterdir()))==1
                                    results["duplicateServiceRequest"]=reject("ZTF_ISSUER_ATTEMPT_ALREADY_CONSUMED",mark)
                                    results["serviceRequestBoundToR4AndObserver"]=True
                                pending=scratch/"pending"
                                pending.mkdir()
                                launch_nonce=uuid4().hex
                                def publish(handoff_packet=handoff):
                                    return publish_pending(pending, identity(pending,directory=True),
                                        authority=authority,handoff=handoff_packet,configuration=config,
                                        observer=independently_observed,launch_nonce=launch_nonce,
                                        logon_sid=request["logonSid"], preflight=controller.preflight)
                                results["wrongEnrollmentBeforePublication"]=reject("ZTF_SERVICE_DELIVERY_SCOPE",
                                    lambda:publish(dict(handoff,sessionNonce="0"*32)))
                                assert not list(pending.iterdir())
                                pin=publish()
                                expected=pending/(claim["sessionNonce"]+".json")
                                assert list(pending.iterdir())==[expected]
                                loaded=read_pending(config,pending,Path.read_bytes)
                                assert sha256(loaded).hexdigest()==pin
                                published=json.loads(loaded)
                                assert (published["issuerAddress"],published["observerAddress"])==service_endpoints(launch_nonce)
                                with bind_request(loaded,**args) as (_, matched, matched_claim, peer, _):
                                    assert matched==authority.read() and matched_claim==claim and peer.pid==observer.pid
                                results["pendingWrittenReadAndBound"]=True
                                results["duplicatePublication"]=reject("ZTF_SERVICE_DELIVERY_EXISTS",publish)
                                assert sha256(expected.read_bytes()).hexdigest()==pin
                                configuration_file=scratch/"observer-config.json"
                                configuration_file.write_bytes(wire(config))
                                observer_pin=sha256(b"observer fixture").hexdigest()
                                argv_observer=[str(Path(__file__)), "observer", str(state), str(work_base),
                                    str(configuration_file), request["logonSid"], observer_pin]
                                with worker(argv[:-1]+argv_observer+["valid"]) as observer_job:
                                    peer=observe_spawn(observer_job)
                                    try:
                                        ctl=ObserverControl(observer_job,peer,config,request["logonSid"],observer_pin)
                                        address=service_endpoints(launch_nonce)[1]
                                        assert ctl.configure(authority,handoff,launch_nonce,"1"*64,address)
                                        results["observerAcknowledgedOwnAttempt"]=True
                                        results["duplicateHandoffRefused"]=reject("ZTF_OBSERVER_HANDOFF_REPLAY",
                                            lambda:ctl.configure(authority,handoff,launch_nonce,"1"*64,address))
                                    finally:
                                        peer.close()
                                assert observer_job.returncode==0
                                with worker(argv[:-1]+argv_observer+["badAck"]) as wrong_ack:
                                    peer=observe_spawn(wrong_ack)
                                    try:
                                        ctl=ObserverControl(wrong_ack,peer,config,request["logonSid"],observer_pin)
                                        results["badReadyAckRefused"]=reject("ZTF_OBSERVER_HANDOFF_READY",
                                            lambda:ctl.configure(authority,handoff,launch_nonce,"1"*64,address))
                                    finally:
                                        peer.close()
                                with worker(argv[:-1]+argv_observer+["valid"]) as different_process:
                                    _send(different_process.stdin,dict(schema=SCHEMA,request=b64encode(loaded).decode("ascii"),
                                                                      launchNonce=launch_nonce,liveToken="1"*64))
                                    assert read_reply(different_process.stdout,8)=={
                                        "error":"ZTF_OBSERVER_HANDOFF_PROCESS"}
                                    results["handoffForDifferentProcessRefused"]=True
                                consumed = scratch/"scm-consumed"
                                consumed.mkdir()
                                plan = dict(configuration=config, seconds=15, workBase=work_base,
                                            logonSid=request["logonSid"], observerPublic="witness-key",
                                            observerSha256="a"*64, blobSha256="b"*64, bridgeSha256="c"*64,
                                            consumptionIdentity=identity(consumed,directory=True))
                                stop = Event()
                                seen = []
                                def serve(**options):
                                    assert options["authority"].read()==authority.read()
                                    assert options["claim"]==claim and options["observer"].pid==observer.pid
                                    assert options["grant_sha256"]==grant and options["configuration"] is config
                                    seen.append(options["service_sid"])
                                    stop.set()
                                    reject("ZTF_SCM_ORIENTATION_STOPPED", options["authority"].read)
                                def serve_attempt(candidate, verify=True):
                                    def request_bytes(conf):
                                        assert verify and conf is config
                                        return wire(candidate)
                                    _run_attempt(raw=request_bytes, plan=plan, state=state,
                                                 consumption=consumed, bridge=probe/"ponte-sonda.cjs",
                                                 stop=stop, ready=lambda: None,
                                                 verify_configuration=lambda config: verify and verify_signed_configuration(
                                                     node, probe/"ponte-sonda.cjs", config),
                                                 verify_join=lambda config, live, claim: join_before_consumption(
                                                     probe/"ponte-sonda.cjs",config,live,claim),
                                                 serve=serve)
                                results["wrongLogon"] = reject("ZTF_SCM_ORIENTATION_LOGON",
                                    lambda:serve_attempt(dict(request,logonSid="S-1-5-5-0-99999")))
                                results["wrongClaimBeforeConsume"] = reject("MARS_CLAIM_PROOF_SCOPE",
                                    lambda:serve_attempt(dict(request,handoff=dict(handoff,claimSha256="0"*64))))
                                results["wrongNonceBeforeConsume"] = reject("ZTF_PROBE_AUTH_CLAIM",
                                    lambda:serve_attempt(dict(request,handoff=dict(handoff,sessionNonce="0"*32))))
                                assert not list(consumed.iterdir())
                                results["rejectedBeforeReadingPending"]=reject("ZTF_SCM_ORIENTATION_PREFLIGHT",
                                    lambda:serve_attempt(request, verify=False))
                                serve_attempt(published)
                                assert len(seen)==1 and len(list(consumed.iterdir()))==1
                                results["cancelledBeforeRestart"]=reject("ZTF_SCM_ORIENTATION_PREFLIGHT",
                                                                        lambda:serve_attempt(published))
                                stop.clear()
                                results["sameRequestRestart"]=reject("ZTF_ISSUER_ATTEMPT_ALREADY_CONSUMED",
                                                                     lambda:serve_attempt(published))
                                assert len(seen)==1
                            finally:
                                independently_observed.close()
                            observer.stdin.write(b"exit\n")
                            observer.stdin.flush()
                            assert observer.wait(timeout=5)==0
                    finally:
                        guard.close()
                        original.close()
                    witness.stdin.write(b"exit\n")
                    witness.stdin.flush()
                    assert witness.wait(timeout=5) == 0
                send(guardian, dict(command="RELEASE"))
                assert read_reply(guardian.stdout, 5)["status"] == "LEASE_RELEASED"
                assert guardian.wait(timeout=5) == 0 and not guardian.stderr.read()
                results["releasedAfterWitnessExit"] = (state / f"{lease}-released.json").is_file()
                assert results["releasedAfterWitnessExit"] and not (state / "active.json").exists()
        return results


def mock_observer(state, work, config_file, logon, pin, mode):
    config=json.loads(Path(config_file).read_bytes())
    if mode=="badAck":
        sys.stdin.buffer.readline()
        _send(sys.stdout.buffer,dict(schema=READY,pid=os.getpid(),serviceRequestSha256="0"*64,
                                   publicSha256=pin,address="wrong"))
        sys.stdin.buffer.readline()
        return 0
    def observe(**attempt):
        assert attempt["authority"].read()==attempt["admitted"]
        assert attempt["claim"]["sessionNonce"] and attempt["live_token"]=="1"*64
        assert attempt["ready"](service_endpoints(attempt["nonce"])[1],b"fixture",pin)
        sys.stdin.buffer.readline()
    try:
        _receive(sys.stdin.buffer,sys.stdout.buffer,state=Path(state),work_base=Path(work),
                 configuration=config,verify_configuration=lambda config:verify_signed_configuration(
                     node,probe/"ponte-sonda.cjs",config),expected_logon_sid=logon,observer_sha256=pin,observe=observe)
    except ValueError as exc:
        _send(sys.stdout.buffer,{"error":str(exc)})
        return 2
    return 0

if sys.argv[1:2]==["observer"]:
    raise SystemExit(mock_observer(*sys.argv[2:]))
print(json.dumps(dict(results=execute(), fixtureSignatures=True, canonicalRegistryRead=False,
                      productionAdmission=False, pixInsightStarted=False, coordinatorSha256=r4_pin), indent=2))