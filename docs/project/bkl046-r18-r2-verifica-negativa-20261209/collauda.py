"""Exercise the actual producer branches without requesting Windows elevation."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parent
PRIOR = ROOT.parent / "BKL046-R18-R2-Verifica-Rapporto-20261209"


def main(output):
    wrapper = runpy.run_path(str(ROOT / "verifica.py"))
    prior = wrapper["load_previous"]()
    fixture_source = PRIOR / "collauda.py"
    if sha256(fixture_source.read_bytes()).hexdigest() != "c8b04483da59bb5ca52dcb2d1ee6e47e6a5d69a58ea114203b0a693f5fc1ca92":
        raise ValueError("Synthetic predecessor fixture differs")
    sys.path.insert(0, str(PRIOR))
    fixture = runpy.run_path(str(fixture_source))["fixture"]
    record = fixture()
    record["brokerTerminal"].update(timeouts=0, waitErrors={}, statusErrors={}, inconsistentSignaled=0,
                                    noticeError=None)
    role_absent = record["childAttestation"][-1]
    refusal = role_absent["proof"]
    completed = deepcopy(record["childAttestation"][0]["proof"])
    positive = {
        "first_early": (refusal, "preinterpreter_refusal"),
        "second_early": (dict(refusal, exitCode=0xc0000142), "preinterpreter_refusal"),
        "interpreter_only": (dict(refusal, exitCode=1, interpreterVerified=True), "interpreter_only"),
        "full_nonzero_library": (dict(completed, nativeLibraries={"gdi32.dll": 5, "ole32.dll": 0}), "full_attestation"),
    }
    failures = {
        "unlisted_early": dict(refusal, exitCode=5),
        "early_still_active": dict(refusal, exitCode=259),
        "early_success_code": dict(refusal, exitCode=37),
        "early_with_library": dict(refusal, nativeLibraries={"gdi32.dll": 0, "ole32.dll": 0}),
        "interpreter_wrong_exit": dict(refusal, interpreterVerified=True),
        "nonbool_flags": dict(refusal, userObjectsVerified=0),
        "desktop_without_interpreter": dict(completed, interpreterVerified=False),
        "active_input_desktop": dict(completed, activeInputDesktop=True),
        "wrong_mismatch_set": dict(completed, mismatchesRejected=[]),
    }
    invalid_terminal = {
        "absent_telemetry": {"exitCode": 0},
        "negative_counter": dict(record["brokerTerminal"], timeouts=-1),
        "invalid_wait_key": dict(record["brokerTerminal"], waitErrors={"cancelled": 1}),
        "invalid_status_count": dict(record["brokerTerminal"], statusErrors={"6": 0}),
        "invalid_notice": dict(record["brokerTerminal"], noticeError={"type": "OSError"}),
    }
    summary = {"accepted": {}, "rejected": {}, "previousFalseAcceptances": [],
               "liveDiagnosticExecuted": False, "admissionAuthorized": False, "nativeExecutions": 0}
    with TemporaryDirectory() as working:
        path = Path(working) / "report.json"

        def verify():
            path.write_text(json.dumps(record), encoding="utf-8")
            return wrapper["inspect"](path)

        def reject(label):
            try:
                verify()
            except ValueError as error:
                summary["rejected"][label] = str(error)
            else:
                raise ValueError(f"Impossible producer output accepted: {label}")
            if prior["validate"](record)["contentMeetsDiagnosticChecks"]:
                summary["previousFalseAcceptances"].append(label)

        for label, (proof, mode) in positive.items():
            role_absent["proof"] = proof
            result = verify()
            if (result["roleAbsentObservation"] != mode or result["productionQualified"]
                    or result["admissionAuthorized"] or result["provenanceVerifiedByThisTool"]):
                raise ValueError(f"Valid producer output misclassified: {label}")
            summary["accepted"][label] = mode
        terminal = record["brokerTerminal"]
        record["brokerTerminal"] = dict(terminal, timeouts=3, waitErrors={"4294967295/6": 1},
                                        statusErrors={"6": 2}, inconsistentSignaled=1,
                                        noticeError={"type": "BrokenPipeError", "errno": 32, "winerror": None})
        if not verify()["contentMeetsDiagnosticChecks"]:
            raise ValueError("Recovered broker telemetry misclassified")
        summary["accepted"]["recovered_broker_observation"] = "terminal_observed"
        record["brokerTerminal"] = terminal
        for label, proof in failures.items():
            role_absent["proof"] = proof
            reject(label)
        role_absent["proof"] = refusal
        for label, broken in invalid_terminal.items():
            record["brokerTerminal"] = broken
            reject(label)
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(summary, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
