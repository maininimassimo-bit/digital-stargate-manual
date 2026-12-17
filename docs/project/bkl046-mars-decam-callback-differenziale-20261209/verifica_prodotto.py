"""Verify SPFC output against the frozen input for the admitted differential arm."""

from hashlib import sha256
import json
from pathlib import Path
from types import MappingProxyType


MANIFEST_SHA = "052d7a2a54a21192ad39914932580b22ee7863e4544b58707e3ee12a4fee548f"
DECODER_SHA = "2718f158c560d349e24bacd99b6f52c12b1475ea360c1aea185634c85e8b1835"
ARMS = ("original", "gradientOnly", "gradientAndSources")
SESSION_SCOPE = ("operation", "reservation", "session", "request")


def digest(data):
    return sha256(data).hexdigest()


def pinned(file, expected):
    data = file.read_bytes()
    if digest(data) != expected:
        raise ValueError(f"DECAM_SPFC_FROZEN_INPUT:{file.name}")
    return data


def bind_product_verifier(assets, decoder_path, *, session_scope, invocations, assert_live):
    """Create the callback from the same scope the admitted parent already owns."""
    assets, decoder_path = map(Path, (assets, decoder_path))
    if (set(session_scope) != set(SESSION_SCOPE) or type(session_scope["session"]) is not int
            or session_scope["session"] < 1
            or any(not isinstance(session_scope[key], str) or not session_scope[key]
                   for key in ("operation", "reservation", "request"))
            or set(invocations) != set(ARMS)
            or any(not isinstance(value, str) or not value for value in invocations.values())
            or len(set(invocations.values())) != len(ARMS) or not callable(assert_live)):
        raise ValueError("DECAM_SPFC_DIFFERENTIAL_PLAN_SCOPE")
    fixed_scope = MappingProxyType(dict(session_scope))
    slots = dict(invocations)

    def require_live():
        if assert_live(fixed_scope) is not True:
            raise ValueError("DECAM_SPFC_DIFFERENTIAL_ADMISSION")

    require_live()
    manifest = json.loads(pinned(assets / "manifest.json", MANIFEST_SHA))
    decoder = {"__name__": "decam_pinned_differential_xisf", "__file__": str(decoder_path)}
    exec(compile(pinned(decoder_path, DECODER_SHA), str(decoder_path), "exec"), decoder)
    originals = {}
    source_pins = {}
    for arm in ARMS:
        entry = manifest["original"] if arm == "original" else manifest["variants"][arm]
        name, pin = entry["name"], entry["sha256"]
        if Path(name).name != name or decoder["input_pin"]("Orion", arm) != pin:
            raise ValueError("DECAM_SPFC_DIFFERENTIAL_INPUT_BINDING")
        original = pinned(assets / name, pin)
        if len(original) != entry["bytes"]:
            raise ValueError("DECAM_SPFC_DIFFERENTIAL_INPUT_SIZE")
        originals[arm], source_pins[arm] = original, pin
        require_live()

    def verify_product(slot, data):
        arm = slot.get("arm")
        if (not isinstance(arm, str) or arm not in originals or slot.get("field") != "Orion"
                or slot.get("invocation") != slots[arm] or type(data) is not bytes
                or any(type(slot.get(key)) is not type(value) or slot[key] != value for key, value in fixed_scope.items())):
            raise ValueError("DECAM_SPFC_DIFFERENTIAL_PRODUCT_SCOPE")
        require_live()
        product_pin = digest(data)
        proof = decoder["verify"]("Orion", originals[arm], data, product_pin, arm=arm)
        if (proof["field"] != "Orion" or proof["arm"] != arm or proof["xisfSha256"] != product_pin
                or proof["inputFitsSha256"] != source_pins[arm] or proof["samplesCompared"] != 8376324
                or proof["pixelValuesEqual"] is not True or proof["wcsKeywordSamples"] != 1089):
            raise ValueError("DECAM_SPFC_DIFFERENTIAL_PROOF")
        require_live()
        return proof

    return verify_product
