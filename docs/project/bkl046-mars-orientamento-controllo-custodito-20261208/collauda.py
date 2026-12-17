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
sys.path[:0] = [str(here), str(repo / "BKL046-MARS-ZTF-V9-Custodia-Launcher-20261208"),
                str(repo / "BKL046-MARS-ZTF-V9-Preflight-Autorita-20261208"), str(probe)]

from applicazione import observe_spawn
from controllo_custodito import hold_controller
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


print(json.dumps(dict(results=execute(), fixtureSignatures=True, canonicalRegistryRead=False,
                      productionAdmission=False, pixInsightStarted=False, coordinatorSha256=r4_pin), indent=2))
