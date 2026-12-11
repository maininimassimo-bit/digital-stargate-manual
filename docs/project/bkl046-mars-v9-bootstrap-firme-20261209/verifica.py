"""Verify the SCM boundary using the real bridge and four ephemeral signing roles."""
from base64 import b64decode, b64encode
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
NODE = Path("C:/Program Files/DSG-MARS-v12-Signer/node.exe")


def digest(raw):
    return sha256(raw).hexdigest()


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode("ascii")


def reject(call, reason):
    try:
        call()
    except ValueError as exc:
        assert str(exc) == reason, str(exc)
    else:
        raise AssertionError(reason)


def main():
    source = HERE.parent / "BKL046-MARS-V9-Pacchetto-Sonda-Integrata-20261209" / "prepara.py"
    assert digest(source.read_bytes()) == "3a31305f377712d30c4c6624f60905ecab53b2bfb221232abfcd09cfc274056f"
    assert digest(NODE.read_bytes()) == "b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484"
    build = runpy.run_path(str(source))["build"]
    bootstrap = HERE / "avvio-protetto.py"
    verified = runpy.run_path(str(bootstrap))["verified_dispatch"]
    attempts = []

    def boundary(service, pin):
        assert service.__module__ == "dispatcher_sonda" and service.__name__ == "run_service"
        attempts.append(pin)
        return 37

    with TemporaryDirectory(prefix="mars-scm-signed-", dir=HERE) as name, \
         TemporaryDirectory(prefix="DSG-MARS-claim-fixture-", dir="O:/") as claims:
        stage = Path(name) / "orientation"
        manifest_pin = build(stage)
        assert manifest_pin == "957321e33ae305c7445c3707fa9ccf5348ec10eb6019c8a81d2d366756a43cb1"
        loader_pin = digest((stage / "carica_scm.py").read_bytes())
        bridge_pin = digest((stage / "probe" / "ponte-sonda.cjs").read_bytes())

        def configuration(scenario):
            args = [str(NODE), str(HERE / "genera-fixture.cjs"), manifest_pin, claims, scenario]
            return json.loads(subprocess.check_output(args))

        def run(config, bridge_sha=bridge_pin):
            plan = dict(schema="ZTF_ORIENTATION_SCM_PLAN_V1", configuration=config, workBase="O:/fixture",
                        consumptionIdentity=[1, 2, 3], observerPublic="fixture", observerSha256="3"*64,
                        blobSha256="4"*64, bridgeSha256=bridge_sha, logonSid="S-1-5-5-7-8", seconds=10,
                        interactivePlanSha256="6"*64, interactiveLauncherSha256="7"*64)
            raw = wire(plan)
            (stage / "plan.json").write_bytes(raw)
            return verified(stage, [loader_pin, manifest_pin, digest(raw), config["trustSha256"]], boundary)

        valid = configuration("valid")
        assert run(valid) == 37 and len(attempts) == 1
        owner = json.loads(b64decode(valid["ownerRaw"], validate=True))
        owner["signature"] = b64encode(bytes(64)).decode("ascii")
        forged = dict(valid, ownerRaw=b64encode(wire(owner)).decode("ascii"))
        reject(lambda: run(forged), "MARS_AUTH_SIGNATURE")
        reject(lambda: run(configuration("expired")), "ZTF_PROBE_AUTH_ENROLLMENT_TIME")
        reject(lambda: run(dict(valid, claimIdentity="1:2:3")), "MARS_CLAIM_DIRECTORY_PIN")
        reject(lambda: run(valid, "8"*64), "ZTF_BOOT_AUTHORITY_RUNTIME")
        assert len(attempts) == 1 and not list(Path(claims).iterdir())
    return dict(bootstrapSha256=digest(bootstrap.read_bytes()), manifestSha256=manifest_pin,
                realNodeBridge=True, actualEd25519FixtureSignatures=True, canonicalClaimsConsumed=0,
                rejectedCases=4, scmDispatchSimulated=True, serviceStarted=False,
                admissionRequested=False, pixInsightStarted=False)


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True))
