from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
import json
import runpy
import subprocess
import sys
import tempfile

runtime, staging, adapter, seal_path, archive_path, target = sys.argv[1:]
sys.path.insert(0, runtime)
from astropy.io import fits

staging = Path(staging)
base = Path("O:/")
fixture = base / "BKL046-MARS-roundtrip-rilascio-v4/rilettura-2/success"
package = staging / "BKL051-F06-chiusura-naturale-v1"
engine = base / "BKL046-MARS-roundtrip-ricevuta-motore-v1/stato.py"
verifier = staging / "BKL046-MARS-roundtrip-fascicolo-v1/verifica.py"
module = runpy.run_path(adapter)
digest, pin = module["hex_digest"], module["pin"]
pin(engine, "bcca0bef9c3edaef5c14309765f40a4c00a7ace97d9011b4fa4bbab3b8b4775d")
pin(verifier, "d20f9314fc6017db72e900b42647ff7a87fd7f5ee354ed253206c3909d92b719")
native_check = runpy.run_path(engine)
for rel, expected in {
    "tools/scientific_transients/native_read_locks.py": "e87c2880ef4f089da9da8709c23080fc7a495746be3f429840193c6dfc393bca",
    "tools/scientific_transients/local_registry.py": "ca73d90a4039edac4f60fed12d08bd361baefbc3efe45e2520cccaf2fcc674f6",
    "tools/pixinsight/local_pilot/broker.py": "704e65f75ff65049046c31cbd99073ece665aa4bf529d47cf507c9615abeced4",
}.items():
    pin(package / rel, expected)
sys.path.insert(0, str(package))
from tools.scientific_transients.native_read_locks import NativeReadLocks

seal = runpy.run_path(seal_path)["add_missing_checksums"]
publish = runpy.run_path(archive_path)["publish"]
native_receipt = (fixture / "native-receipt.json").read_bytes()
native_product = (fixture / "native-output.fits").read_bytes()
record = json.loads(native_receipt)
scope = record["scope"]
marker = (fixture / "marker.txt").read_bytes().strip() + b"\n"
native_check["verify_engine_end"](scope, native_receipt, marker)
assert digest(native_product) == record["product"]["sha256"]
with fits.open(BytesIO(native_product), memmap=False) as stack:
    header = stack[0].header.copy()
    offset = stack[0].fileinfo()["datLoc"]
del header["CHECKSUM"]
del header["DATASUM"]
payload = header.tostring(endcard=True, padding=True).encode("ascii") + native_product[offset:]
record["product"]["sha256"] = digest(payload)
record["product"]["bytes"] = len(payload)
fixture_receipt = json.dumps(record, separators=(",", ":")).encode()
fixture_marker = marker.rsplit(b" ", 1)[0] + b" " + digest(fixture_receipt).encode() + b"\n"

with tempfile.TemporaryDirectory(prefix="mars-custody-", dir=target) as path:
    scratch = Path(path)
    entry = scratch / "run"
    entry.mkdir()
    original = entry / "testimone.fits"
    original.write_bytes((fixture / original.name).read_bytes())
    raw_file = entry / "native-output.fits"
    receipt = entry / "native-receipt.json"
    raw_file.write_bytes(payload)
    receipt.write_bytes(fixture_receipt)

    def score(derived, output_pin):
        proc = subprocess.run(
            [sys.executable, "-I", "-B", "-S", str(verifier), runtime, "readback", str(entry),
             str(derived), output_pin, scope["inputSha256"]],
            capture_output=True, text=True, timeout=30, check=True,
        )
        return json.loads(proc.stdout)["result"]

    def trial(s=scope, m=fixture_marker):
        return module["keep_derived"](
            s, m, entry, scratch, verify_engine_end=native_check["verify_engine_end"],
            locks=NativeReadLocks, seal=seal, score=score, guard=lambda: True,
        )

    with trial() as (confirm, derived):
        proof = confirm()
        assert proof["receiptSha256"] == digest(fixture_receipt)
        assert proof["productSha256"] == digest(payload)
        assert proof["derivedSha256"] != proof["productSha256"]
        command = """import json,sys
report=[]
for name in sys.argv[1:]:
    try:
        with open(name,'r+b'):
            report.append(False)
    except PermissionError:
        report.append(True)
print(json.dumps(report))
"""
        observed = subprocess.run(
            [sys.executable, "-I", "-B", "-S", "-c", command, str(raw_file), str(receipt), str(derived)],
            capture_output=True, text=True, timeout=10, check=True,
        )
        denied = json.loads(observed.stdout)
        assert denied == [True, True, True]
        assert confirm() == proof
        published = scratch / "evidence.zip"
        evidence = publish(entry, derived, published, confirm)
        duplicate = publish(entry, derived, scratch / "repeat.zip", confirm)
        assert duplicate == evidence

        def stop_before_publish():
            phase.append(True)
            if len(phase) == 2:
                raise RuntimeError("INTERRUPTED_BEFORE_RENAME")
            return confirm()

        phase = []
        interrupted = scratch / "interrupted.zip"
        try:
            publish(entry, derived, interrupted, stop_before_publish)
        except RuntimeError as exc:
            assert str(exc) == "INTERRUPTED_BEFORE_RENAME"
        else:
            raise AssertionError("Interrupted archive published")
        assert not interrupted.exists()

        def create_racing_destination():
            phase.append(True)
            if len(phase) == 2:
                collided.write_bytes(b"existing destination")
            return confirm()

        phase = []
        collided = scratch / "collision.zip"
        try:
            publish(entry, derived, collided, create_racing_destination)
        except FileExistsError:
            pass
        else:
            raise AssertionError("Colliding destination replaced")
        assert collided.read_bytes() == b"existing destination"
        assert not list(scratch.glob(".mars-fits-stage-*"))
    assert raw_file.read_bytes() == payload and receipt.read_bytes() == fixture_receipt
    assert not derived.exists()
    with ZipFile(published) as bundle:
        index_raw = bundle.read("manifest.json")
        assert digest(index_raw) == evidence["manifestSha256"]
        index = json.loads(index_raw)
        assert index["reservation"] == scope["reservation"]
        assert set(bundle.namelist()) == set(index["members"]) | {"manifest.json"}
        for leaf, expected in index["members"].items():
            assert digest(bundle.read(leaf)) == expected
        assert bundle.read("native-output.fits") == payload
        assert bundle.read("native-receipt.json") == fixture_receipt
        assert digest(bundle.read("derived.fits")) == proof["derivedSha256"]
    assert digest(published.read_bytes()) == evidence["archiveSha256"]
    kept = Path(target) / "fascicolo-fixture.zip"
    with kept.open("xb") as file:
        file.write(published.read_bytes())
    assert digest(kept.read_bytes()) == evidence["archiveSha256"]

    rejected = {}
    for case, case_scope, case_marker in (
        ("oldMarker", scope, marker),
        ("foreignScope", dict(scope, producerPid=scope["producerPid"]+1), fixture_marker),
    ):
        try:
            with trial(case_scope, case_marker):
                raise AssertionError("Unexpected successful trial")
        except ValueError as exc:
            rejected[case] = str(exc)
    assert rejected == {"oldMarker": "MARS_FORMAT_TERMINAL_BINDING", "foreignScope": "MARS_FORMAT_RECEIPT_SCOPE"}

print(json.dumps(dict(schema="BKL046_MARS_DERIVED_FITS_ARCHIVE_FIXTURE_V1", evidence=evidence,
    interruptionPublishedNothing=True, racingDestinationUnchanged=True, repeatArchiveIdentical=True,
    receiptMarkerAndRawDigestBound=True, proof=proof, distinctProcessWriteDenied=denied,
    rawFilesUnchanged=True, derivedFixtureRemoved=True, rejected=rejected,
    terminalFixtureAdapted=True, activatedProduction=False, nativeAdmissionRequested=False), indent=2))
