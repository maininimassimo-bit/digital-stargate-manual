"""Verify R18 negative-path evidence against the pinned report producer."""
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import sys


ROOT = Path(__file__).resolve().parent
PRIOR = ROOT.parent / "BKL046-R18-R2-Verifica-Rapporto-20261209"
VERIFIER_PIN = "b5f86265a7d5cb7bb3da7b0223fdc8facc53a5ab89a563989873c59c1d15b089"
DWORD_MAX = 0xffffffff
EARLY_REFUSALS = (0xc0000022, 0xc0000142)


def load_previous():
    source = PRIOR / "verifica.py"
    if sha256(source.read_bytes()).hexdigest() != VERIFIER_PIN:
        raise ValueError("PREVIOUS_VERIFIER_PIN")
    return runpy.run_path(str(source))


def uint(value, maximum=DWORD_MAX):
    return type(value) is int and 0 <= value <= maximum


def counter_map(value, pattern):
    return isinstance(value, dict) and all(
        re.fullmatch(pattern, key) is not None
        and all(uint(int(part)) for part in key.split("/"))
        and uint(count) and count > 0
        for key, count in value.items())


def validate_terminal(broker, required):
    expected = {"exitCode", "timeouts", "waitErrors", "statusErrors", "inconsistentSignaled", "noticeError"}
    required(set(broker) == expected
             and uint(broker["timeouts"]) and uint(broker["inconsistentSignaled"])
             and counter_map(broker["waitErrors"], r"[0-9]{1,10}/[0-9]{1,10}")
             and counter_map(broker["statusErrors"], r"[0-9]{1,10}"),
             "BROKER_TERMINAL_TELEMETRY")
    notice = broker["noticeError"]
    required(notice is None or (
        isinstance(notice, dict) and set(notice) == {"type", "errno", "winerror"}
        and isinstance(notice["type"], str) and bool(notice["type"])
        and all(notice[key] is None or type(notice[key]) is int for key in ("errno", "winerror"))),
        "BROKER_NOTICE_TELEMETRY")


def validate_role_absent(proof, prior):
    required = prior["require"]
    interpreted, objects, code = (proof.get(key) for key in ("interpreterVerified", "userObjectsVerified", "exitCode"))
    required(type(interpreted) is bool and type(objects) is bool, "ROLE_ABSENT_ATTESTATION_STATE")
    if not objects:
        valid = code == 1 if interpreted else code in EARLY_REFUSALS
        required(valid and all(key not in proof for key in ("activeInputDesktop", "nativeLibraries", "mismatchesRejected")),
                 "ROLE_ABSENT_DENIAL_EVIDENCE")
        return "interpreter_only" if interpreted else "preinterpreter_refusal"
    libraries = proof.get("nativeLibraries")
    required(interpreted and code == 37 and proof.get("activeInputDesktop") is False
             and prior["fields"](libraries, ("gdi32.dll", "ole32.dll"))
             and all(type(value) is int for value in libraries.values())
             and proof.get("mismatchesRejected") == prior["MISMATCHES"],
             "ROLE_ABSENT_COMPLETION_EVIDENCE")
    return "full_attestation"


def inspect(path):
    prior = load_previous()
    with path.open("rb") as stream:
        raw = stream.read(1024*1024+1)
    prior["require"](len(raw) <= 1024*1024, "REPORT_TOO_LARGE")
    record = json.loads(raw, object_pairs_hook=prior["unique"], parse_constant=prior["numeric_constant"])
    result = prior["validate"](record)
    validate_terminal(record["brokerTerminal"], prior["require"])
    mode = validate_role_absent(record["childAttestation"][-1]["proof"], prior)
    return dict(result, reportSha256=sha256(raw).hexdigest(),
                expectedCandidateSha256=prior["CANDIDATE"], roleAbsentObservation=mode)


if __name__ == "__main__":
    try:
        print(json.dumps(inspect(Path(sys.argv[1])), sort_keys=True))
    except (ValueError, OSError) as exc:
        print(json.dumps({"contentMeetsDiagnosticChecks": False, "error": str(exc),
                          "admissionAuthorized": False}, sort_keys=True))
        raise SystemExit(2)
