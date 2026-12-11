"""Exercise the launcher preflight against exact installed assets and fixture signatures."""
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

here = Path(__file__).parent
bridge_root = Path("O:/BKL046-MARS-ZTF-V9-Orientation-Plan-Bridge-20261207")
probe = bridge_root / "probe"
sys.path[:0] = [str(here), str(probe)]

from preflight_autorita import (PACKETS, canonical_subject, installed_pins,
                              signed_configuration, verify_signed_configuration)

node = Path(sys.argv[1])
bridge = probe / "ponte-sonda.cjs"
assets = {
    "launcherSha256": bridge_root / "manifest.json",
    "pixInsightSha256": Path("C:/Program Files/PixInsight/bin/PixInsight.exe"),
    "r4ManifestSha256": Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/MANIFEST-R4.json"),
    "frozenInputsSha256": probe / "piano-statico.json",
}
pins = installed_pins(assets)
assert pins["pixInsightSha256"] == "76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943"
assert pins["r4ManifestSha256"] == "61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150"
assert pins["frozenInputsSha256"] == "974d8d14180eb65727b6d55805b705a0383fc10d8f3587df2f887ec869dccb12"


def run(*args):
    return subprocess.run([str(node), *map(str, args)], input=b"", capture_output=True,
                          check=True, timeout=10).stdout


def refuse(expected, operation):
    try:
        operation()
    except ValueError as exc:
        assert str(exc) == expected, str(exc)
    else:
        raise AssertionError(expected)
    return expected


def fixture(script, pins_path):
    raw = json.loads(run(script, pins_path))
    return ({key: b64decode(raw["config"][key], validate=True) for key in PACKETS},
            b64decode(raw["foreignRq"], validate=True))


with tempfile.TemporaryDirectory(prefix="orientation-preflight-", dir="O:/") as folder:
    scratch = Path(folder)
    claims = scratch / "claims"
    claims.mkdir()
    claim_identity = run("-e", "console.log(require(process.argv[1]).directoryIdentity(process.argv[2]))",
                         probe / "consumo-sonda.cjs", claims).decode().strip()
    source = probe / "firma-fixture.cjs"
    pins_path = scratch / "pins.json"
    pins_path.write_text(json.dumps(pins), encoding="ascii")
    packets, other_rq = fixture(source, pins_path)
    trust = sha256(packets["trustRaw"]).hexdigest()
    assert canonical_subject(pins) == packets["subjectRaw"]

    def prepare(bundle, trusted=trust, actual=assets):
        return signed_configuration(actual, bundle, trusted, claims, claim_identity)

    def verify(bundle, trusted=trust):
        return verify_signed_configuration(node, bridge, prepare(bundle, trusted))

    assert verify(packets)
    results = {
        "valid": True,
        "foreignTrust": refuse("ZTF_ORIENTATION_PREFLIGHT_TRUST", lambda: prepare(packets, "0"*64)),
        "differentSubject": refuse("ZTF_ORIENTATION_PREFLIGHT_SUBJECT",
                                   lambda: prepare(dict(packets, subjectRaw=packets["subjectRaw"]+b" "))),
        "wrongArbReference": refuse("ZTF_PROBE_AUTH_RQ", lambda: verify(dict(packets, rqRaw=other_rq))),
    }
    altered = scratch / "manifest-altered.json"
    altered.write_bytes(assets["launcherSha256"].read_bytes()+b"\n")
    results["differentLauncher"] = refuse(
        "ZTF_ORIENTATION_PREFLIGHT_SUBJECT",
        lambda: prepare(packets, actual=dict(assets, launcherSha256=altered)))
    expired = scratch / "fixture-expired.cjs"
    fixture_source = source.read_text(encoding="utf-8")
    assert fixture_source.count("expiresAtMs:Date.now()+60000") == 1
    expired.write_text(fixture_source.replace("expiresAtMs:Date.now()+60000", "expiresAtMs:Date.now()-1"),
                       encoding="utf-8")
    old, _ = fixture(expired, pins_path)
    results["expiredEnrollment"] = refuse("ZTF_PROBE_AUTH_ENROLLMENT_TIME",
                                         lambda: verify(old, sha256(old["trustRaw"]).hexdigest()))
    assert not list(claims.iterdir())
print(json.dumps(dict(results=results, installedPins=pins, fixtureSignatures=True,
                      claimFilesCreated=0, registryRead=False, nativeAdmission=False, pixInsightStarted=False),
                 indent=2))
