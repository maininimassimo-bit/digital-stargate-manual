"""Read the same signed plan at the installer and restricted service boundaries."""
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
NODE = Path("C:/Program Files/DSG-MARS-v12-Signer/node.exe")


def digest(raw):
    return sha256(raw).hexdigest()


def main():
    source = ROOT / "BKL046-MARS-V9-Pacchetto-Sonda-Integrata-20261209" / "prepara.py"
    assert digest(source.read_bytes()) == "3a31305f377712d30c4c6624f60905ecab53b2bfb221232abfcd09cfc274056f"
    assert digest(NODE.read_bytes()) == "b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484"
    build = runpy.run_path(str(source))["build"]
    bootstrap = ROOT / "BKL046-MARS-V9-Bootstrap-Firme-20261209" / "avvio-protetto.py"
    assert digest(bootstrap.read_bytes()) == "57979a8a71a40b0d82847cde757aa98f9cd2327c379d265c2dc6e291051693bd"
    bridge = runpy.run_path(str(bootstrap))["verified_dispatch"]
    proposal = ROOT / "BKL046-MARS-V9-Controller-CURRENT-R4-20261209" / "fixture" / "proposal.json"
    dispatched = []

    def boundary(service, pin):
        assert service.__module__ == "dispatcher_sonda" and service.__name__ == "run_service"
        dispatched.append(pin)
        return 37

    with TemporaryDirectory(prefix="mars-scm-plan-", dir=HERE) as name, \
         TemporaryDirectory(prefix="DSG-MARS-claim-fixture-", dir="O:/") as claims:
        stage = Path(name) / "orientation"
        manifest_pin = build(stage)
        command = [str(NODE), str(HERE / "piano-fixture.cjs"), str(stage), str(proposal), str(bootstrap), claims]
        fixture = json.loads(subprocess.check_output(command))
        assert fixture["changedUnsignedPlanRejected"]

        def bootstrap_options(packet):
            scope = packet["scope"]
            names = ("loaderSha256", "manifestSha256", "planSha256", "trustSha256")
            pins = [scope[key] for key in names]
            plan = b64decode(packet["planRaw"], validate=True)
            assert scope["bootstrapSha256"] == digest(bootstrap.read_bytes())
            assert scope["manifestSha256"] == manifest_pin and scope["planSha256"] == digest(plan)
            assert packet["configuredImagePath"].endswith(" ".join([scope["bootstrapSha256"], *pins]))
            (stage / "plan.json").write_bytes(plan)
            return pins

        pins = bootstrap_options(fixture["valid"])
        assert bridge(stage, pins, boundary) == 37 and dispatched == [pins[2]]
        changed = bootstrap_options(fixture["altered"])
        try:
            bridge(stage, changed, boundary)
        except ValueError as exc:
            assert str(exc) == "MARS_AUTH_SIGNATURE"
        else:
            raise AssertionError("Invalid runtime grant reached SCM")
        assert dispatched == [pins[2]] and not list(Path(claims).iterdir())
    return dict(manifestSha256=manifest_pin, bootstrapSha256=digest(bootstrap.read_bytes()),
                samePlanAtInstallerAndBootstrap=True, sharedEphemeralSigningRoles=4,
                unsignedPlanModificationRejected=True, invalidOperatorGrantRejectedDespiteNewInstallMandate=True,
                fixtureAuthority=True, scmDispatchSimulated=True, serviceStarted=False,
                admissionRequested=False, pixInsightStarted=False)


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True))
