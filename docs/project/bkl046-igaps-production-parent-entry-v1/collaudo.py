"""Offline preflight against the installed R4 and synthetic, temporary inputs."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
import parent_entry as entry


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value), encoding="utf-8")
    return digest(path)


def main(node):
    bundle = Path(__file__).resolve().parent
    members = {name: digest(bundle / name)
               for name in entry.MODULES | {"parent_entry.py"}}
    for name in members:
        if name.endswith(".py"):
            compile((bundle / name).read_bytes(), name, "exec")
    cases = {}
    with TemporaryDirectory(prefix="preflight-", dir=bundle) as tmp:
        place = Path(tmp)
        dispatch = place / "dispatch"
        numerical = place / "numerical"
        nested = dispatch / "nested"
        for folder in (dispatch, numerical, nested):
            folder.mkdir(parents=True, exist_ok=True)

        def examine(name, expected=None, *, wrong_pin=False, foreign_host=False,
                    member=None, foreign_trust=False, roots=None, wrong_r4=False):
            subject = place / "subject.json"
            policy = place / "policy.json"
            trust = place / "trust.json"
            member_pins = dict(members)
            if member:
                member_pins[member] = "0" * 64
            subject_pin = write(subject, {
                "scope": "BKL046_IGAPS_COMPLETE_VM_LAUNCHER",
                "operation": "BKL046_IGAPS_NATIVE_BILINEAR_DSG_SHARED_001",
                "memberSha256": member_pins,
            })
            trust_pin = write(trust, {
                "schema": "BKL046_IGAPS_PARENT_CHANNEL_TRUST_V1",
                "subjectSha256": "0" * 64 if foreign_trust else subject_pin,
                "channelNonce": "0" * 32,
            })
            r4_pins = dict(entry.R4)
            if wrong_r4:
                r4_pins["MANIFEST-R4.json"] = "0" * 64
            policy_pin = write(policy, {
                "schema": "BKL046_IGAPS_PRODUCTION_PARENT_POLICY_V1",
                "host": "DSG-SHARED",
                "r4Root": str(entry.ROOT),
                "r4Pins": r4_pins,
                "pythonSha256": digest(Path(sys.executable)),
                "node": str(node),
                "nodeSha256": digest(node),
                "subjectFile": str(subject),
                "subjectSha256": subject_pin,
                "parentTrustFile": str(trust),
                "parentTrustSha256": trust_pin,
                "dispatchRoot": str(dispatch),
                "numericalRoot": str(numerical if roots is None else roots),
            })
            env = dict(os.environ)
            if foreign_host:
                env["COMPUTERNAME"] = "FOREIGN-FIXTURE"
            run = subprocess.run([
                sys.executable, "-I", "-S", "-B", str(bundle / "parent_entry.py"),
                "inspect", str(policy), "0" * 64 if wrong_pin else policy_pin,
            ], env=env, capture_output=True, text=True, timeout=25)
            if expected is None:
                if run.returncode:
                    raise RuntimeError(run.stderr)
                result = json.loads(run.stdout)
                assert result["verifiedMembers"] == len(entry.MODULES), result
                assert result["canonicalR4ReadOnlyVerified"], result
                assert not result["activeReservationQueried"] and not result["pixInsightStarted"]
                cases[name] = result
            else:
                last_line = run.stderr.rstrip().splitlines()[-1] if run.stderr else ""
                if not run.returncode or last_line != "ValueError: " + expected:
                    raise RuntimeError((name, run.returncode, run.stdout, run.stderr))
                cases[name] = expected

        examine("installed")
        examine("policyPin", "IGAPS_ENTRY_COMPONENT_PIN", wrong_pin=True)
        examine("foreignHost", "IGAPS_ENTRY_HOST", foreign_host=True)
        examine("r4Policy", "IGAPS_ENTRY_R4_POLICY", wrong_r4=True)
        examine("memberPin", "IGAPS_ENTRY_COMPONENT_PIN", member="native_parent.py")
        examine("entryPin", "IGAPS_ENTRY_COMPONENT_PIN", member="parent_entry.py")
        examine("trustSubject", "IGAPS_ENTRY_TRUST_SCOPE", foreign_trust=True)
        examine("sameRoot", "IGAPS_ENTRY_SHARING_WORK_ROOT", roots=dispatch)
        examine("aliasedRoot", "IGAPS_ENTRY_SHARING_WORK_ROOT", roots=str(dispatch).upper())
        examine("nestedRoot", "IGAPS_ENTRY_SHARING_WORK_ROOT", roots=nested)

    capture = subprocess.run(
        entry.capture_command({name: (bundle / name).read_bytes()
                               for name in entry.MODULES}),
        input=b"{}", capture_output=True, timeout=10,
    )
    if capture.returncode == 0 or b"unexpected capture identity" not in capture.stderr or capture.stdout:
        raise RuntimeError(("pinned capture worker", capture.returncode, capture.stderr))
    cases["captureWorker"] = "PINNED_MODULES_LOADED_INVALID_IDENTITY_REJECTED"
    print(json.dumps({"cases": cases, "r4FilesVerified": sorted(entry.R4),
                      "admissionRequested": False, "serveInvoked": False}, indent=2))


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())