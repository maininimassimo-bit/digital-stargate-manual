"""Replay actual close/release validation with historical synthetic inputs."""
from contextlib import ExitStack
from copy import deepcopy
from io import BytesIO
from pathlib import Path
import json
import runpy
import subprocess
import sys
import tempfile
import time

runtime, staging, adapter, seal_path = sys.argv[1:]
sys.path.insert(0, runtime)
from astropy.io import fits

staging = Path(staging)
directory = Path("O:/BKL046-MARS-roundtrip-rilascio-v4")
fixture = directory / "rilettura-2/success"
package = staging / "BKL051-F06-chiusura-naturale-v1"
verifier = staging / "BKL046-MARS-roundtrip-fascicolo-v1/verifica.py"
adapter = runpy.run_path(adapter)
digest, pin = adapter["hex_digest"], adapter["pin"]
pin(directory / "chiusura.py", "65bd1babee16789e126aa3190398e8ef29e49bb9f63c39602121a9d5f5b69a47")
pin(verifier, "d20f9314fc6017db72e900b42647ff7a87fd7f5ee354ed253206c3909d92b719")
sys.path[:0] = [str(directory), str(package)]
from chiusura import complete, seal_evidence
from rilascio import validate_release, encode
from stato import verify_engine_end
from tools.scientific_transients.native_read_locks import NativeReadLocks

for rel, expected in {
    "tools/scientific_transients/native_read_locks.py": "e87c2880ef4f089da9da8709c23080fc7a495746be3f429840193c6dfc393bca",
    "tools/scientific_transients/local_registry.py": "ca73d90a4039edac4f60fed12d08bd361baefbc3efe45e2520cccaf2fcc674f6",
    "tools/pixinsight/local_pilot/broker.py": "704e65f75ff65049046c31cbd99073ece665aa4bf529d47cf507c9615abeced4",
}.items():
    pin(package / rel, expected)
seal = runpy.run_path(seal_path)["add_missing_checksums"]

observation = json.loads((fixture / "observation.json").read_bytes())
receipt = json.loads((fixture / "native-receipt.json").read_bytes())
scope = receipt["scope"]
request = observation["request"]
target = dict(observation["exit"], **{
    key: request[key] for key in ("request", "claimSha256", "sessionNonce")
})
target.update(reservation=scope["reservation"], hwnd=100, session=scope["session"])
target.update({key: observation["evidence"][key] for key in (
    "originalSha256", "parentPid", "parentCreationFiletime"
)})

native = (fixture / "native-output.fits").read_bytes()
assert digest(native) == receipt["product"]["sha256"]
with fits.open(BytesIO(native), memmap=False) as stack:
    header = stack[0].header.copy()
    offset = stack[0].fileinfo()["datLoc"]
del header["CHECKSUM"]
del header["DATASUM"]
payload = header.tostring(endcard=True, padding=True).encode("ascii") + native[offset:]
receipt["product"]["sha256"] = digest(payload)
raw_receipt = encode(receipt)
template = deepcopy(observation["evidence"]["observation"])
template["receiptSha256"] = digest(raw_receipt)
template["console"]["terminal"] = template["console"]["terminal"].rsplit(" ", 1)[0] + " " + digest(raw_receipt)

with tempfile.TemporaryDirectory(prefix="mars-close-derived-") as work:
    root = Path(work)
    for name in ("testimone.fits", "frame.png"):
        (root / name).write_bytes((fixture / name).read_bytes())
    (root / "native-receipt.json").write_bytes(raw_receipt)
    (root / "native-output.fits").write_bytes(payload)
    closed = False
    close_calls = 0

    def guard_registry():
        return True

    def guard():
        assert not closed
        return True

    def score(derived, expected):
        proc = subprocess.run(
            [sys.executable, "-I", "-B", "-S", str(verifier), runtime, "readback", work,
             str(derived), expected, scope["inputSha256"]],
            capture_output=True, text=True, timeout=30, check=True,
        )
        return json.loads(proc.stdout)["result"]

    globals_ = complete.__globals__

    def observe(*args):
        return deepcopy(template)

    def invoke(utility, ticket, frame, *, close):
        global close_calls
        assert close and not closed
        close_calls += 1
        return dict(closePosted=True, **{key: target[key] for key in (
            "pid", "hwnd", "session", "creationFiletime", "reservation", "request"
        )})

    def keep(folder, expected_scope, line, *, package, dependencies, verifier, guard):
        from contextlib import contextmanager

        @contextmanager
        def enter():
            with adapter["keep_derived"](
                expected_scope, line, folder, root, verify_engine_end=verify_engine_end,
                locks=NativeReadLocks, seal=seal, score=score, guard=guard,
            ) as (confirm, _):
                yield confirm
        return enter()

    globals_.update(observe=observe, invoke=invoke, keep_verified=keep)

    def authorize(candidate):
        assert candidate["reservation"] == target["reservation"] and candidate["request"] == target["request"]
        return dict(candidate, validUntilMs=time.time_ns()//1000000+60000, closeGrantSha256="a"*64)

    def wait_exit():
        global closed
        assert close_calls == 1
        closed = True
        return observation["exit"]

    with ExitStack() as held:
        facts = complete(
            root, target, scope, {}, package=package, dependencies=runtime, guard=guard,
            guard_registry=guard_registry, authorize=authorize, wait_exit=wait_exit, custody=held,
        )
    assert close_calls == 1 and facts["exit"]["exitCode"] == 0
    proof = facts["evidence"]["product"]
    assert proof["receiptSha256"] == digest(raw_receipt) and proof["productSha256"] == digest(payload)
    assert proof["derivedSha256"] == proof["verifierResult"]["sha256"]
    assert facts["request"]["evidenceSha256"] == seal_evidence(facts["evidence"])
    assert not list(root.glob("mars-derived-*"))
    assert (root / "native-output.fits").read_bytes() == payload

exit_proof = encode({key: value for key, value in facts.items() if key != "closeGrantSha256"})
release = dict(facts["request"], action="RELEASE", closeGrantSha256=facts["closeGrantSha256"],
               exitProofSha256=digest(exit_proof), validUntilMs=time.time_ns()//1000000+60000)
release_pin = validate_release(release, facts, exit_proof, target, 0)
altered = deepcopy(facts)
altered["evidence"]["product"]["derivedSha256"] = "0"*64
altered_exit = encode({key: value for key, value in altered.items() if key != "closeGrantSha256"})
try:
    validate_release(release, altered, altered_exit, target, 0)
except ValueError as exc:
    assert str(exc) == "MARS_RELEASE_PARENT_SCOPE"
else:
    raise AssertionError("Altered derived digest accepted")

print(json.dumps(dict(schema="BKL046_MARS_DERIVED_FITS_CLOSE_RELEASE_REPLAY_V1",
    rawSha256=proof["productSha256"], derivedSha256=proof["derivedSha256"],
    closeEvidenceSha256=facts["request"]["evidenceSha256"], fixtureReleasePermitSha256=release_pin,
    alteredDerivedDigestRejected="MARS_RELEASE_PARENT_SCOPE",
    realCloseFunctionReplayed=True, realReleaseVerifierReplayed=True,
    windowAndAuthorityCallbacksSimulated=True, canonicalReleaseSent=False, nativeAdmissionRequested=False), indent=2))

