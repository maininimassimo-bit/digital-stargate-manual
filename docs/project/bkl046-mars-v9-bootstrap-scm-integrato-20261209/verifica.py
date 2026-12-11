"""Run the candidate bootstrap through pinned byte and dispatcher-boundary checks."""
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BOOT = HERE / "avvio-protetto.py"


def digest(raw):
    return sha256(raw).hexdigest()


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode("ascii")


def encode(raw):
    return b64encode(raw).decode("ascii")


def reject(call, reason):
    try:
        call()
    except ValueError as exc:
        assert str(exc) == reason, str(exc)
    else:
        raise AssertionError(reason)


def main():
    source = ROOT / "BKL046-MARS-V9-Pacchetto-Sonda-Integrata-20261209" / "prepara.py"
    assert digest(source.read_bytes()) == "3a31305f377712d30c4c6624f60905ecab53b2bfb221232abfcd09cfc274056f"
    builder = runpy.run_path(str(source))["build"]
    verified = runpy.run_path(str(BOOT))["verified_dispatch"]
    attempts = []

    def boundary(service, pin):
        assert service.__module__ == "dispatcher_sonda" and service.__name__ == "run_service"
        attempts.append(pin)
        return 37

    with TemporaryDirectory(prefix="mars-bootstrap-", dir=HERE) as name:
        stage = Path(name) / "orientation"
        manifest_pin = builder(stage)
        loader = stage / "carica_scm.py"
        loader_pin = digest(loader.read_bytes())
        assert loader_pin == "cca0e926f0c083d189cee3b3ab55bcb7ebc2576293d638515a02f839cb8245b8"
        assert manifest_pin == "957321e33ae305c7445c3707fa9ccf5348ec10eb6019c8a81d2d366756a43cb1"
        installed = dict(launcherSha256=manifest_pin, pixInsightSha256="0"*64,
                         r4ManifestSha256="1"*64, frozenInputsSha256="2"*64)
        subject = wire(dict(schema="ZTF_ORIENTATION_SUBJECT_V1", operation="BKL046_MARS_ZTF_ORIENTATION_ONLY",
                            host="DSG-SHARED", qualification="READ_ONLY_ORIENTATION", **installed))
        trust = b"fixture trust at pinned bootstrap boundary"
        trust_pin = digest(trust)
        config = {name: encode(b"fixture packet") for name in ("arbRaw","rqRaw","enrollmentRaw","ownerRaw")}
        config.update(trustRaw=encode(trust), trustSha256=trust_pin, subjectRaw=encode(subject),
                      subjectSha256=digest(subject), installed=installed,
                      claimDirectory="O:/fixture", claimIdentity="1:2:3")
        plan = dict(schema="ZTF_ORIENTATION_SCM_PLAN_V1", configuration=config, workBase="O:/fixture",
                    consumptionIdentity=[1, 2, 3], observerPublic="fixture", observerSha256="3"*64,
                    blobSha256="4"*64, bridgeSha256="5"*64, logonSid="S-1-5-5-7-8", seconds=10,
                    interactivePlanSha256="6"*64, interactiveLauncherSha256="7"*64)
        target = stage / "plan.json"

        def save():
            raw = wire(plan)
            target.write_bytes(raw)
            return digest(raw)

        plan_pin = save()
        pins = [loader_pin, manifest_pin, plan_pin, trust_pin]
        assert verified(stage, pins, boundary) == 37 and attempts == [plan_pin]
        reject(lambda: verified(stage, ["8"*64, *pins[1:]], boundary), "ZTF_BOOT_LOADER_PIN")
        reject(lambda: verified(stage, [loader_pin, "8"*64, *pins[2:]], boundary), "ZTF_LOADER_MANIFEST_PIN")
        reject(lambda: verified(stage, [*pins[:3], "8"*64], boundary), "ZTF_BOOT_TRUST_PIN")
        config["subjectSha256"] = "8"*64
        changed_pin = save()
        reject(lambda: verified(stage, pins, boundary), "ZTF_BOOT_PLAN_PIN")
        reject(lambda: verified(stage, [*pins[:2], changed_pin, trust_pin], boundary), "ZTF_BOOT_SUBJECT_PIN")
        del config["ownerRaw"]
        missing_pin = save()
        reject(lambda: verified(stage, [*pins[:2], missing_pin, trust_pin], boundary), "ZTF_BOOT_AUTHORITY_FIELDS")
        result = subprocess.run([sys.executable, "-I", "-S", "-B", str(BOOT), *pins], capture_output=True)
        assert result.returncode != 0 and b"ZTF_BOOT_ROOT" in result.stderr and attempts == [plan_pin]
    return dict(bootstrapSha256=digest(BOOT.read_bytes()), manifestSha256=manifest_pin,
                realDispatcherBoundary=True, rejectedCases=7, authorityPacketsSimulated=True,
                scmDispatchSimulated=True, serviceStarted=False, admissionRequested=False, pixInsightStarted=False)


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True))
