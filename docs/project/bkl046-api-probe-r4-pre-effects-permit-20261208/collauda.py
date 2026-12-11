from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("effects_permit", ROOT / "permesso.py")
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


def main(node, scratch, output):
    sources = []
    roles = ("statistics", "uint16-frame", "pair-statistics", "adapter", "compatibility-probe", "owner")
    for role in roles:
        raw = b"sentinel();" if role == "statistics" else b"/* fixture source */"
        sources.append(dict(role=role, raw=raw, sha256=sha256(raw).hexdigest()))
    cases = {
        "valid": None,
        "noPermit": "CAL_API_EFFECTS_PERMIT_EXPIRED_OR_CANCELLED",
        "stageLoss": "CAL_API_EFFECTS_PERMIT_EXPIRED_OR_CANCELLED",
        "wrongBytes": "CAL_API_EFFECTS_PERMIT_PIN",
        "wrongLength": "CAL_API_EFFECTS_PERMIT_SIZE",
        "priorPermit": "CAL_API_EFFECTS_PERMIT_PIN",
        "cancelled": "CAL_API_EFFECTS_PERMIT_EXPIRED_OR_CANCELLED",
        "closeFailed": "FIXTURE_FILE_CLOSE",
    }
    results = {}
    prior_token = None
    with tempfile.TemporaryDirectory(dir=scratch, prefix="DSG-effects-fixture-") as work:
        for index, (case, expected) in enumerate(cases.items()):
            operation = f"{index + 1:032x}"
            leaf = Path(work) / operation
            leaf.mkdir()
            binding = dict(operationRef=operation, sessionNonce="a" * 32,
                           planSha256="b" * 64, implementationSha256="c" * 64)
            entry, token = gate.entry(sources, binding, leaf.as_posix(), deadline_ms=1020000,
                                      maximum_seconds=10, wait_seconds=1)
            assert token not in entry and token.hex().encode() not in entry
            assert entry.index(b"CAL_API_EFFECTS_PERMIT_PIN") < entry.index(b"sentinel();")
            entry_file = leaf / "entry.js"
            entry_file.write_bytes(entry)
            if case in ("valid", "cancelled", "closeFailed"):
                gate.publish(leaf, token, lambda: True)
                try:
                    gate.publish(leaf, token, lambda: True)
                except ValueError as exc:
                    assert str(exc) == "PERMIT_ORIGINAL_PRECHECK"
                else:
                    raise AssertionError("existing permit was replaced")
            elif case == "stageLoss":
                checks = iter((True, False))
                try:
                    gate.publish(leaf, token, lambda: next(checks))
                except ValueError as exc:
                    assert str(exc) == "PERMIT_ORIGINAL_POSTCHECK"
                else:
                    raise AssertionError("permit published after loss")
                assert not list(leaf.glob("*.pending")) and not (leaf / gate.LEAF).exists()
            elif case in ("wrongBytes", "wrongLength", "priorPermit"):
                raw = {"wrongBytes": bytes([token[0] ^ 1]) + token[1:],
                       "wrongLength": token[:-1], "priorPermit": prior_token}[case]
                (leaf / gate.LEAF).write_bytes(raw)
            if case == "cancelled":
                (leaf / "cancel.json").touch()
            if case == "valid":
                prior_token = token
            fault = "close-failure" if case == "closeFailed" else "none"
            proof = json.loads(subprocess.check_output([str(node), str(ROOT / "esegui-replica.cjs"),
                                                        str(entry_file), fault], timeout=10))
            assert proof["error"] == expected and proof["effects"] == proof["owner"] == int(expected is None), proof
            assert proof["opened"] == proof["closed"] == int(case not in ("noPermit", "stageLoss", "cancelled"))
            results[case] = proof
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump({"schema":"BKL046_API_PROBE_R4_PRE_EFFECTS_PERMIT_REPLICA_V1", "cases":results,
                   "generatedCandidateBeforeAnySourceBody":True, "nativeAdmissionRequested":False,
                   "pixInsightStarted":False, "scientificClosures":0, "nativePjsrRuntimeTested":False},
                  file, sort_keys=True, indent=2)
        file.write("\n")


if __name__ == "__main__":
    main(*(Path(x).resolve() for x in sys.argv[1:]))
