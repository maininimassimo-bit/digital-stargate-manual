"""Exercise the pinned Node stages with receipt pins from Windows-held files."""
from hashlib import sha256
import json
import os
from pathlib import Path
from queue import Queue
import runpy
import subprocess
import sys
import tempfile
from threading import Thread
from uuid import uuid4

HERE = Path(__file__).parent
OUTPUT = HERE.parent
NODE = Path("C:/Program Files/DSG-MARS-v12-Signer/node.exe")
LOCKS = OUTPUT / "BKL046-MARS-DECam-Gaia-custodia-v1/custodia_gaia.py"
PACKAGE = OUTPUT / "BKL051-F06-bootstrap-compose-v1/package"
CUSTODY = OUTPUT / "BKL046-MARS-ZTF-Pin-Custodia-NTFS-20261206/custodia_ztf.py"
BUNDLE = OUTPUT / "BKL046-MARS-ZTF-Custodia-Stadi-v2-20261206/bundle-pjsr.js"
PINS = (
    "8af29ef24395b2a8c3d053a9000eb4d4a4a86425ff953c50e9bce74f3ea1797d",
    "d4e34a1738a99cd7859d3da291a59237e736de6fbd79edf28e02df985446b8ea",
    "53e60f40477470f4a9b21c0ae851d40b70b91ad0f8d77b49be827ea34b4ababf",
)
SUBJECT = "4ed8b8d81306b071e700f0930575e7e0de1830f3b28c3963a3c4a3817c5a2994"
ROLES = {
    "Gaia": ("Orion", "calibration"),
    "OrionBase": ("Orion", "calibratedImage"),
    "OrionIdentity": ("Orion", "identityExport"),
    "OrionModel": ("Orion", "model"),
    "OrionTreatment": ("Orion", "treatedImage"),
    "M20Base": ("M20", "calibratedImage"),
    "M20Identity": ("M20", "identityExport"),
    "M20Console": ("M20", "console"),
    "M20After": ("M20", "afterSnapshot"),
}
SEQUENCE = ["captureGaia", "runSpfc", "verifyIdentity", "tryMgc", "applyModelToCopy",
            "verifyOrionCustody", "runSpfc", "verifyIdentity", "tryMgc", "verifyM20Diagnostic"]


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def exercise(case, implementation, safe, api):
    with tempfile.TemporaryDirectory(prefix="replica-", dir=HERE) as scratch:
        reservation = str(uuid4())
        root = Path(scratch) / reservation
        root.mkdir()
        scope = dict(subjectSha256=SUBJECT, request="test-request", reservation=reservation)
        binding = dict(operation="BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC", request=scope["request"],
                       reservation=reservation, session=1)
        fields = {"Orion": "orion-test", "M20": "m20-test"}
        slots = {key: {**binding, "invocation": invocation, "field": key} for key, invocation in fields.items()}
        expected = {}
        content = {}
        for role, (field, name) in ROLES.items():
            raw = b"frozen M20 baseline" if role in ("M20Base", "M20After") else role.encode("ascii")
            path = root / f"stage-{implementation['FIELDS'][field]}-{implementation['ARTIFACTS'][name][0]}"
            path.write_bytes(raw)
            expected[field, name] = implementation["identity"](path)
            content[role] = raw

        witness = subprocess.Popen([sys.executable, "-I", "-S", "-B", "-c", "import sys; sys.stdin.buffer.read(1)"],
                                   stdin=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW)
        owner = None
        try:
            def active():
                return witness.poll() is None and (case != "admissionLost" or len(steps) < 1)

            owner = implementation["HeldArtifacts"](
                root, scope=binding, invocations=fields, safe_path=safe, api=api,
                assert_live=lambda _: active(), attested_identity=lambda slot, name, *_: expected[slot["field"], name])
            steps = []

            def pin(role, *, first=False, final=False):
                field, name = ROLES[role]
                slot, raw = slots[field], content[role]
                if first:
                    owner.verify_before_mgc(slot, len(raw), digest(raw),
                        lambda observed, data: {"field": observed["field"], "xisfSha256": digest(data)})
                elif final or role not in pins:
                    require(owner.read(slot, name, len(raw), digest(raw)) == raw, "File contents changed")
                value = owner.stage_pin(slot, name)
                require(role not in pins or pins[role] == value, "Receipt identity changed")
                pins[role] = value
                return value

            pins = {}

            def respond(method, args):
                if method == "scope":
                    return scope
                require(args and args[0] == scope, "Out-of-scope Node request")
                if method == "assertCurrentAdmission":
                    return active()
                require(active(), "Stage called without fixture admission")
                require(method == SEQUENCE[len(steps)], "Stage order changed")
                if method == "captureGaia":
                    result = dict(catalogProfileVerified=True, queryCones=17, capture=pin("Gaia"))
                elif method == "runSpfc":
                    request = args[1]
                    field = request["field"]
                    baseline = pin(field + "Base", first=True)
                    if field == "M20" and case == "aliasOrionBaseline":
                        baseline = pin("OrionBase")
                    result = dict(field=field, stage="POST_SPFC_BEFORE_MGC", activeFilter=request["filter"],
                                  activeQe=request["qe"], verifiedDnMapping=True, effectiveResponseVerified=True,
                                  baseline=baseline)
                elif method == "verifyIdentity":
                    field = args[1]["field"]
                    result = dict(field=field, stage="POST_SPFC_BEFORE_MGC", source=args[1]["pin"],
                                  artifact=pin(field + "Identity"), matchesEncoding=True)
                elif method == "tryMgc":
                    request = args[1]
                    field = request["field"]
                    result = dict(field=field, source=request["baseline"], attempted=True, atlasSha256=request["atlasSha256"],
                                  channel=request["channel"], validModel=field == "Orion", treatmentPublished=False,
                                  model=pin("OrionModel") if field == "Orion" else None)
                elif method == "applyModelToCopy":
                    result = dict(field="Orion", source=args[1]["baseline"], artifact=pin("OrionTreatment"))
                elif method == "verifyOrionCustody":
                    require(pin("OrionBase", final=True) == args[1]["baseline"], "Orion changed")
                    result = dict(field="Orion", sameOriginalCustody=True)
                elif method == "verifyM20Diagnostic":
                    console = pin("M20Console")
                    after = pin("M20After")
                    baseline = pin("M20Base", final=True)
                    require(after["sha256"] == baseline["sha256"] and after["objectId"] != baseline["objectId"],
                            "M20 fixture must have distinct snapshots of identical bytes")
                    if case == "aliasM20Console":
                        console = baseline
                    result = dict(field="M20", console=console, after=after, nativeReason="NO_ATLAS_COVERAGE",
                                  reasonIndependentlyVerified=True)
                else:
                    raise ValueError("Unexpected method")
                steps.append(method)
                return {**scope, **result}

            with subprocess.Popen([str(NODE), str(HERE / "stadi.cjs"), str(BUNDLE)], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, text=True, encoding="utf-8",
                                  creationflags=subprocess.CREATE_NO_WINDOW) as child:
                received = Queue()
                def read_lines():
                    for line in child.stdout:
                        received.put(line)
                    received.put(None)
                Thread(target=read_lines, daemon=True).start()
                try:
                    while True:
                        line = received.get(timeout=10)
                        require(line is not None, "Node ended before disposition")
                        record = json.loads(line)
                        if "done" in record:
                            outcome = record["done"]
                            break
                        result = respond(record["method"], record["args"])
                        child.stdin.write(json.dumps({"result": result}, separators=(",", ":")) + "\n")
                        child.stdin.flush()
                    require(child.wait(timeout=10) == 0, "Node exit failure")
                finally:
                    if child.poll() is None:
                        child.kill()
                        child.wait(timeout=10)
            status = outcome.get("rejected") or outcome["accepted"]["m20"]
            if case == "ordinary":
                require(len({value["objectId"] for value in pins.values()}) == len(ROLES), "Unverified pin roles")
            return dict(case=case, outcome=status, callbacks=len(steps), heldRoles=len(pins))
        finally:
            witness.stdin.close()
            witness.wait(timeout=10)
            if owner is not None:
                owner.release_original(lambda actual: actual == binding and witness.returncode == 0)


def main():
    require(os.environ["COMPUTERNAME"].upper() == "DSG-SHARED", "Wrong VM")
    for path, target in zip((LOCKS, CUSTODY, BUNDLE), PINS):
        require(digest(path.read_bytes()) == target, f"Source changed: {path.name}")
    safe, api = runpy.run_path(str(LOCKS))["load_windows_io"](PACKAGE)
    impl = runpy.run_path(str(CUSTODY))
    expected = {
        "ordinary": ("NO_COVERAGE_EVIDENCE_COLLECTED_REVIEW_PENDING", 10, 9),
        "aliasOrionBaseline": ("MARS_ARTIFACT_ALIAS:M20:baseline:Orion:baseline", 7, 6),
        "aliasM20Console": ("MARS_ARTIFACT_ALIAS:M20:console:M20:baseline", 10, 9),
        "admissionLost": ("MARS_ADMISSION_LOST", 1, 1),
    }
    results = []
    for case, (status, stages, roles) in expected.items():
        result = exercise(case, impl, safe, api)
        require((result["outcome"], result["callbacks"], result["heldRoles"]) == (status, stages, roles), str(result))
        results.append(result)
    print(json.dumps({"schema": "BKL046_ZTF_NTFS_STAGES_PIPE_FIXTURE_V1", "host": "DSG-SHARED",
                      "sourceSha256": dict(lock=PINS[0], custody=PINS[1], bundle=PINS[2]), "cases": results,
                      "realNodePythonPipes": True, "realFileHandles": True, "gaiaSimulated": True,
                      "admissionSimulated": True, "pixInsightStarted": False, "scientificClosures": 0}, indent=2))


if __name__ == "__main__":
    main()
