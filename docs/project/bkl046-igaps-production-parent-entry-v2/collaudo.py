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
from archive_readback import root_id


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
            archive_paths = {
                "K_HOSTED_VM": bundle,
                "H_PHYSICAL": Path("//172.30.246.1/DSG-H-Codex$/coordinatore-r4-bkl046"),
            }
            with TemporaryDirectory(prefix="preflight-h-", dir=archive_paths["H_PHYSICAL"]) as scratch_h:
                archive_paths["H_PHYSICAL"] = Path(scratch_h)
                archive_roots = {role: {"path": str(path.resolve()), "identity": root_id(path.resolve())}
                                 for role, path in archive_paths.items()}
                return invoke(archive_roots, policy, subject, trust, subject_pin, trust_pin, r4_pins,
                              name, expected, wrong_pin, foreign_host, roots)

        def invoke(archive_roots, policy, subject, trust, subject_pin, trust_pin, r4_pins,
                   name, expected, wrong_pin, foreign_host, roots):
            policy_pin = write(policy, {
                "archiveRoots": archive_roots,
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
    # Populate two scratch directories with the real Node publisher.
    with TemporaryDirectory(prefix="readback-", dir=bundle) as k_dir, \
            TemporaryDirectory(prefix="readback-", dir=Path(
                "//172.30.246.1/DSG-H-Codex$/coordinatore-r4-bkl046")) as h_dir:
        k_path, h_path = map(Path, (k_dir, h_dir))
        from archive_readback import PermanentReadback
        roots = {role: {"path": str(root.resolve()), "identity": root_id(root.resolve())}
                 for role, root in (("H_PHYSICAL", h_path), ("K_HOSTED_VM", k_path))}
        archive = PermanentReadback(roots, entry.checked, entry.decode)
        local_zip = k_path / "source.zip"
        from zipfile import ZipFile
        with ZipFile(local_zip, "x") as builder:
            builder.writestr("fixture.txt", "scientific output fixture")
        request = "10000000-1000-4000-9000-000000000001"
        reservation = "20000000-2000-4000-9000-000000000001"
        binding = {"requestId": request, "reservation": reservation}
        publisher = r"O:\BKL046-IGAPS-pubblicazione-permanente-v1\publish_archive.cjs"
        js = """
const [publisher,k,h,source,requestId,reservation,pin]=process.argv.slice(1);
const fs = require('node:fs');
const roots=[['K_HOSTED_VM',k],['H_PHYSICAL',h]].map(([role,path]) =>
    ({role,path,resolved:fs.realpathSync.native(path)}));
const binding={requestId,reservation};
const numeric={...binding,schema:'BKL046_IGAPS_POSTEXIT_EVIDENCE_V1',numericAccepted:true,
    failedPhases:0,releaseAuthorized:false,images:2660,comparisons:3990,
    archiveSha256:pin,contextSha256:'b'.repeat(64),envelopeSha256:'c'.repeat(64)};
console.log(JSON.stringify(require(publisher).createPublisher(roots)({
    ticket:{...binding,ticketSha256:'a'.repeat(64)},grant:binding,
    terminal:{...binding,numeric,archivePath:source}})));
"""
        claim = json.loads(subprocess.check_output(
            [str(node), "-e", js, publisher, str(k_path), str(h_path), str(local_zip),
             request, reservation, digest(local_zip)]))
        assert archive(binding, claim)["copiesVerified"] == 2
        cases["twoPhysicalCopies"] = "NODE_PUBLISHED_PYTHON_VERIFIED"
        archive_name = f"{request}-{reservation}.zip"
        receipt_name = f"{request}-{reservation}.receipt.json"

        def reject(name, expected, callback):
            try:
                callback()
            except expected:
                cases[name] = "REJECTED"
            else:
                raise AssertionError(name)

        reject("wrongReservation", FileNotFoundError,
               lambda: archive(dict(binding, reservation=request), claim))
        reject("traversal", ValueError,
               lambda: archive(dict(binding, requestId="../escape"), claim))
        receipt = h_path / receipt_name
        raw_receipt = receipt.read_bytes()
        receipt.unlink()
        reject("missingReceipt", FileNotFoundError, lambda: archive(binding, claim))
        receipt.write_bytes(raw_receipt + b" ")
        reject("alteredReceipt", ValueError, lambda: archive(binding, claim))
        receipt.write_bytes(raw_receipt)
        zip_path = k_path / archive_name
        zip_path.write_bytes(b"altered")
        reject("alteredZip", ValueError, lambda: archive(binding, claim))
        zip_path.write_bytes(local_zip.read_bytes())
        bad_roots = dict(roots)
        bad_roots["K_HOSTED_VM"] = {**roots["K_HOSTED_VM"], "identity": ("0", "0", "0")}
        reject("wrongRootIdentity", ValueError,
               lambda: PermanentReadback(bad_roots, entry.checked, entry.decode))
        assert archive(binding, claim)["copiesVerified"] == 2

        from contextlib import nullcontext
        from parent_channel import OPERATION, serve
        from archive_readback import valid_ids

        class Lease:
            def check(self):
                return binding

        class Parent:
            state = "NATIVE_EXITED"

            def start(self):
                return {}

            def select(self, title):
                return {}

            def dispatch(self, raw, pin, selector):
                return {}

            def terminal(self, context, read):
                return {"frame": b"fixture", "console": b"fixture",
                        "observation": {}, "exit": {"code": 0}}

        def run_channel(directory, responses):
            folder = k_path / directory
            (folder / request).mkdir(parents=True)
            opened = {**binding, "operation": OPERATION, "subjectSha256": "a" * 64,
                      "originalParent": {"pid": os.getpid()}}
            actions = [
                ("OPEN", opened), ("START", {}), ("SELECT", {"title": "fixture"}),
                ("DISPATCH", {"intentBase64": "", "intentSha256": "", "selector": {}}),
                ("TERMINAL", {"context": {}}), ("FINISH", claim),
            ]
            from io import BytesIO
            frames = BytesIO(b"".join(json.dumps({**binding, "subjectSha256": "a" * 64,
                                  "seq": seq, "action": action, "data": data}).encode() + b"\n"
                                for seq, (action, data) in enumerate(actions, 1)))
            serve(frames.readline, responses.append, json.loads,
                  lambda opened: nullcontext(Lease()), lambda *args: Parent(), folder,
                  read_seal=lambda data: b"", verify_archive=archive, validate_ids=valid_ids)

        positive = []
        run_channel("channel-good", positive)
        assert positive[-1]["status"] == "FINISHED" and positive[-1]["value"]["copiesVerified"] == 2
        invalid = []
        receipt.unlink()
        reject("channelRefusesWithoutReadback", FileNotFoundError,
               lambda: run_channel("channel-bad", invalid))
        assert invalid[-1]["status"] == "NATIVE_EXITED"
        cases["channelRequiresReadback"] = "FINISHED_ONLY_WITH_BOTH_COPIES"

    print(json.dumps({"cases": cases, "r4FilesVerified": sorted(entry.R4),
                      "admissionRequested": False, "productionServeInvoked": False}, indent=2))


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())