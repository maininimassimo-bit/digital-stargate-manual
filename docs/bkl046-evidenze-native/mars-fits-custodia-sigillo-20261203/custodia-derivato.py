"""Offline candidate adapter. The caller must supply the independently observed scope."""
from contextlib import contextmanager, ExitStack
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile


def hex_digest(raw):
    return sha256(raw).hexdigest()


def read_limited(file, limit):
    with file.open("rb") as stream:
        raw = stream.read(limit + 1)
    if not 0 < len(raw) <= limit:
        raise ValueError("MARS_DERIVED_SIZE")
    return raw


def pin(path, expected):
    if hex_digest(path.read_bytes()) != expected:
        raise ValueError(f"MARS_DERIVED_PIN: {path.name}")


@contextmanager
def keep_derived(scope, marker, folder, scratch, *, verify_engine_end, locks,
                 seal, score, guard):
    """Use the existing receipt and locking APIs around the extra derived file."""
    receipt = folder / "native-receipt.json"
    native = folder / "native-output.fits"
    raw_receipt = read_limited(receipt, 8192)
    terminal = verify_engine_end(scope, raw_receipt, marker)
    product = json.loads(raw_receipt)["product"]
    receipt_pin = terminal["receiptSha256"]
    native_pin = terminal["productSha256"]

    with ExitStack() as stack:
        def keep(items):
            locked = locks(items, guard=guard)
            stack.callback(locked.release)
            return locked

        raw_held = keep([
            dict(path=receipt.as_posix(), byteLength=len(raw_receipt), sha256=receipt_pin),
            dict(path=native.as_posix(), byteLength=product["bytes"], sha256=native_pin),
        ])
        raw = read_limited(native, 32768)
        copy = seal(raw, native_pin)
        copy_pin = hex_digest(copy)
        outdir = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix="mars-derived-", dir=scratch)))
        derived = outdir / "derived.fits"
        with derived.open("xb") as file:
            file.write(copy)
        derived_held = keep([dict(path=derived.as_posix(), byteLength=len(copy), sha256=copy_pin)])
        measurements = score(derived, copy_pin)
        if measurements["sha256"] != copy_pin:
            raise ValueError("MARS_DERIVED_SCORE_SCOPE")
        proof = dict(terminal, nativeBytes=len(raw), derivedSha256=copy_pin,
                     derivedBytes=len(copy), verifierResult=measurements)

        def confirm():
            guard()
            raw_held.verify()
            derived_held.verify()
            return deepcopy(proof)

        confirm()
        yield confirm, derived
        confirm()

