"""Check the layout evidence before acting on the original scientific window."""
from hashlib import sha256
import json
import os
import re

LAYOUT = bytes.fromhex("0000803f000000800000003e")
BINDING = (
    "reservation", "descriptorSha256", "bindingSha256", "childPid", "childCreationFiletime",
    "helperPid", "helperCreationFiletime", "generation", "helperReadySha256", "handoffSha256",
)


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def record(raw):
    def unique(pairs):
        row = {}
        for key, value in pairs:
            require(key not in row, "duplicate evidence field")
            row[key] = value
        return row

    return json.loads(raw, object_pairs_hook=unique)


def matches(value, expected):
    return type(value) is dict and value.keys() == expected.keys() and all(
        type(value[key]) is type(original) and value[key] == original
        for key, original in expected.items()
    )


def verify(directory, expected, receipt_pin, read_stable):
    require(set(expected) == set(BINDING), "exact supervisor binding required")
    for key in ("descriptorSha256", "bindingSha256", "generation", "helperReadySha256", "handoffSha256"):
        require(re.fullmatch(r"[a-f0-9]{64}", expected[key]) is not None, "invalid binding digest")
    evidence = {}
    for leaf, limit in (
        ("terminal.json", 4096), ("helper-ready.json", 1024),
        ("handoff.json", 8192), ("handoff.claim.json", 1024), ("output/layout.f32le", 12),
    ):
        evidence[leaf] = read_stable(directory / leaf, limit=limit)

    terminal = evidence["terminal.json"][0]
    require(digest(terminal) == receipt_pin, "terminal receipt digest changed")
    receipt = record(terminal)
    require(type(receipt) is dict and set(receipt) == set(BINDING) | {
        "schema", "layout", "helperExitCode", "drizzleIntegrationCalls",
        "scientificAcceptance", "releaseAuthorized",
    }, "invalid terminal receipt fields")
    require(matches({key: receipt[key] for key in BINDING}, expected), "terminal receipt binding differs")
    require(matches({key: receipt[key] for key in (
        "schema", "helperExitCode", "drizzleIntegrationCalls", "scientificAcceptance", "releaseAuthorized",
    )}, dict(schema="BKL046_PIPE_LAYOUT_NATIVE_SMOKE_RECEIPT_V2", helperExitCode=0,
             drizzleIntegrationCalls=0, scientificAcceptance=False, releaseAuthorized=False)),
             "terminal receipt outside layout-only scope")
    require(digest(evidence["helper-ready.json"][0]) == expected["helperReadySha256"]
            and digest(evidence["handoff.json"][0]) == expected["handoffSha256"],
            "helper announcement or handoff changed")
    claim = record(evidence["handoff.claim.json"][0])
    require(matches(claim, dict(schema="BKL046_HANDOFF_CONSUMED_V1",
                                handoffSha256=expected["handoffSha256"],
                                reservation=expected["reservation"], helperPid=expected["helperPid"],
                                generation=expected["generation"])), "helper claim binding differs")
    layout = evidence["output/layout.f32le"][0]
    require(layout == LAYOUT and matches(receipt["layout"], dict(bytes=12, sha256=digest(layout))),
            "layout evidence differs")
    return evidence


def capture_then_close(directory, expected, receipt_pin, read_stable, verify_live_original, window):
    """Send one ordinary close only after stable receipt, window capture, and live authority."""
    require(verify_live_original() == expected["generation"], "authority generation changed")
    evidence = verify(directory, expected, receipt_pin, read_stable)
    require(verify_live_original() == expected["generation"], "authority generation changed")
    bitmap = window.capture_bmp()
    require(bitmap.startswith(b"BM") and len(bitmap) > 54, "invalid window capture")
    capture = directory / "capture.bmp"
    with capture.open("xb") as stream:
        stream.write(bitmap)
        stream.flush()
        os.fsync(stream.fileno())
    require(read_stable(capture, limit=8192 * 8192 * 4 + 54)[0] == bitmap, "window capture readback changed")
    require(verify(directory, expected, receipt_pin, read_stable) == evidence,
            "terminal evidence identity changed")
    require(verify_live_original() == expected["generation"], "authority generation changed")
    window.request_close_once()
    return dict(terminalSha256=receipt_pin, captureSha256=digest(bitmap))
