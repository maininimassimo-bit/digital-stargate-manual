"""Exercise the inherited parent pipe on the exact R4 guardian in an isolated registry."""
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from uuid import uuid4

here = Path(__file__).parent
repo = here.parent
package = Path("O:/BKL046-MARS-ZTF-V9-Orientation-Plan-Bridge-20261207")
probe = package / "probe"
sys.path[:0] = [str(here), str(repo / "BKL046-MARS-ZTF-V9-Custodia-Launcher-20261208"),
                str(repo / "BKL046-MARS-ZTF-V9-Preflight-Autorita-20261208"),
                str(repo / "BKL046-MARS-ZTF-V9-Controllo-Custodito-20261208"), str(probe)]
import avvia_sonda
import controller_dispatch as controlla_sonda
from controllo_custodito import hold_controller
from dispatch_padre import parent_dispatch_reader
from preflight_autorita import PACKETS, installed_pins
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
assert state.parent.name.startswith("orientation-parent-handoff-") and state.parent.parent==Path("O:/")
assert sha256(source.read_bytes()).hexdigest()==pin
r4=runpy.run_path(str(source))
try:
    raise SystemExit(r4["serve"]("BKL-046",operation,state,r4["scan_pixinsight"]))
except RuntimeError as err:
    if str(err)!="GUARDIAN_INPUT_LOST_OR_OVERSIZE":
        raise
    raise SystemExit(1)
"""


def parent(state, work_root, subject, report):
    configuration = {"subjectSha256": subject}
    read = parent_dispatch_reader(sys.stdin.buffer, configuration=configuration,
        parameters=dict(profile_slot=221, title="Witness", window_class="Test",
                        max_arcsec=0.1, seconds=15), verify_custody=lambda: True)
    def witness(**kw):
        assert kw["authority"].read()["reservation"] == kw["scope"]["reservation"]
        assert kw["configuration"] is configuration and kw["scope"]["subjectSha256"] == subject
        assert kw["claim"]["action"] == "ACQUIRE" and kw["scope"]["request"] == "testimone"
        report.write_text("PARENT_DISPATCH_VERIFIED", encoding="ascii")
        return {"evidenceSha256": "1"*64, "originalExitVerified": True}
    avvia_sonda.run_admitted_probe = witness
    try:
        avvia_sonda.run_from_handoff(sys.stdin.buffer, sys.stdout.buffer,
            state=state, work_base=work_root, read_dispatch=read, profile_directory=work_root,
            bridge=None, fetch_packet=None, verify_capacity=lambda: True)
    except ValueError as exc:
        report.write_text(str(exc), encoding="ascii")
        return 2
    return 0


def run(*argv):
    return subprocess.run(argv, input=b"", capture_output=True, check=True, timeout=10).stdout


def scenario(mode):
    raw = (r4/"coordinator.py").read_bytes()
    assert sha256(raw).hexdigest() == r4_pin
    argv = [sys.executable, "-I", "-S", "-B"]
    with tempfile.TemporaryDirectory(prefix="orientation-parent-handoff-", dir="O:/") as folder:
        scratch = Path(folder)
        source = scratch/"coordinator.py"
        source.write_bytes(raw)
        state, claims, work = (scratch/name for name in ("state", "claims", "work"))
        for path in (state, claims, work):
            path.mkdir()
        pins = scratch/"pins.json"
        pins.write_text(json.dumps(installed_pins(assets)), encoding="ascii")
        fixture = json.loads(run(str(node), str(probe/"firma-fixture.cjs"), str(pins)))
        packets = {key: b64decode(fixture["config"][key], validate=True) for key in PACKETS}
        identity = run(str(node), "-e",
            "console.log(require(process.argv[1]).directoryIdentity(process.argv[2]))",
            str(probe/"consumo-sonda.cjs"), str(claims)).decode().strip()
        common = dict(package_root=package, manifest_name="manifest.json", manifest_sha256=package_pin,
            schema="BKL046_ZTF_ORIENTATION_PLAN_BRIDGE_REPLICA_V1",
            required_members=("probe/controlla_sonda.py", "probe/avvia_sonda.py"),
            node=node, node_sha256=node_pin, assets=assets, packets=packets,
            trust_sha256=sha256(packets["trustRaw"]).hexdigest(), claim_directory=claims, claim_identity=identity)
        report = scratch/"witness.log"
        outcomes = []
        original_popen = controlla_sonda.subprocess.Popen
        original_dispatch = controlla_sonda.dispatch_frame

        def spawn(*args, **kwargs):
            proc = original_popen(*args, **kwargs)
            outcomes.append(proc)
            return proc

        def altered(handoff, data):
            frame = original_dispatch(handoff, data)
            frame["attemptSha256"] = "0"*64
            return frame

        with hold_controller(**common) as (controller, config):
            subject = config["subjectSha256"]
            def dispatch(authority, handoff):
                current = authority.read()
                assert current == handoff["admission"]
                return dict(subjectSha256="0"*64 if mode=="wrongSubject" else subject,
                            request="testimone", nonce=uuid4().hex, liveToken="a"*64)
            controlla_sonda.subprocess.Popen = spawn
            if mode=="wrongAttempt":
                controlla_sonda.dispatch_frame = altered
            try:
                controlla_sonda._run(guardian_argv=argv+["-c",guardian_code,str(source),r4_pin,str(state),OPERATION],
                    parent_argv=argv+[str(Path(__file__)), "parent", str(state),str(work),subject,str(report)],
                    state=state,work_base=work,controller_claim=controller,dispatch=dispatch,
                    preflight=controller.preflight,seconds=15,require_permit=True)
            except FileNotFoundError:
                assert mode=="ordinary"
            except ValueError as exc:
                assert mode!="ordinary" and str(exc)=="ZTF_RELEASE_GUARDIAN_REPLY", str(exc)
            else:
                raise AssertionError("Witness received a release without a permit")
            finally:
                controlla_sonda.subprocess.Popen = original_popen
                controlla_sonda.dispatch_frame = original_dispatch
                for item in reversed(outcomes):
                    item.wait(timeout=10)
                    assert not item.stderr.read()
                    item.stdout.close()
                    item.stderr.close()
        expected = "PARENT_DISPATCH_VERIFIED" if mode=="ordinary" else "ZTF_ORIENTATION_DISPATCH_BINDING"
        assert report.read_text(encoding="ascii")==expected
        assert (state/"active.json").is_file() and not list(state.glob("*-released.json"))
        return expected


if sys.argv[1:2]==["parent"]:
    raise SystemExit(parent(Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4], Path(sys.argv[5])))
print(json.dumps(dict(results={mode:scenario(mode) for mode in ("ordinary","wrongSubject","wrongAttempt")},
                      leaseRetainedWithoutPermit=True, fixtureSignatures=True, canonicalRegistryRead=False,
                      productionAdmission=False, pixInsightStarted=False),indent=2))
