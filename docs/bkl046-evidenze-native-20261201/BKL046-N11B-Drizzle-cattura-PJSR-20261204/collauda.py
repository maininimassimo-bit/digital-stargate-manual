from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile


HERE = Path(__file__).resolve().parent
INPUTS = "38927ba9095fc6787806bfea3a01e0bc6a3d834ff8ad1b7ba50f161e8191039c"
PLAN = "526780857f57a2593fa44ca4a11d6f92482f25a3b45c8fc01c3a4618280bbc92"
ORACLE = "b8d16aa37604b5df8e1b679f9da80b519f62d0d28edb210965ca2260f0e54690"
EVALUATOR = "64512e6c5c193b375e9d6fc65b93156fdcba7fe4280cbf772cce2f019cb6d9fa"
NAMESPACE = "http://www.pixinsight.com/xdrz"
SOURCE_TAG = f"{{{NAMESPACE}}}SourceImage"

ET.register_namespace("", NAMESPACE)
ET.register_namespace("xsi", "http://www.w3.org/2001/XMLSchema-instance")


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(data):
    return sha256(data).hexdigest()


def encode(data):
    return json.dumps(data, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def checked(data, pin):
    need(digest(data) == pin, "INPUT_PIN_MISMATCH")
    return data


def write_once(path, data):
    with path.open("xb") as file:
        file.write(data)
    need(path.read_bytes() == data, "WRITE_READBACK_MISMATCH")


def inputs(path, decode):
    with zipfile.ZipFile(BytesIO(checked(path.read_bytes(), INPUTS))) as package:
        members = package.namelist()
        manifest = decode(package.read("manifest.json"))
        need(len(set(members)) == len(members) and set(members) == set(manifest) | {"manifest.json"}, "ARCHIVE_MEMBERS")
        originals = {}
        for name, row in manifest.items():
            raw = checked(package.read(name), row["sha256"])
            need(len(raw) == row["bytes"], "ARCHIVE_MEMBER_SIZE")
            originals[name] = raw
    return decode(checked(originals["piano.json"], PLAN)), originals


def patch_source(raw, expected, absolute):
    doc = ET.fromstring(raw)
    matches = doc.findall(SOURCE_TAG)
    need(len(matches) == 1 and matches[0].text == expected, "XDRZ_SOURCE_NAME")
    matches[0].text = absolute
    emitted = ET.tostring(doc, encoding="utf-8", xml_declaration=True)
    parsed = ET.fromstring(emitted)
    leaf = parsed.find(SOURCE_TAG)
    need(leaf.text == absolute, "XDRZ_STAGED_SOURCE")
    leaf.text = expected
    need(ET.tostring(parsed) == ET.tostring(ET.fromstring(raw)), "XDRZ_STAGED_CHANGED_OTHER_FIELDS")
    return emitted


def stage(scratch, source_plan, originals, oracle, rows):
    cases = {(c["source"], c["phase"], c["pixfrac"]): c for c in source_plan["cases"]}
    need(len(cases) == len(source_plan["cases"]) == 8, "INPUT_CASES")
    witness = dict(status="COMPLETE", mode="SYNTHETIC_WITNESS", addressing="detector",
                   build=1719, width=66, height=66, outputCenterPixel=[32, 33])
    witness_raw = encode(witness)
    write_once(scratch / "witness.json", witness_raw)
    witness_pin = digest(witness_raw)

    assets = scratch / "assets"
    assets.mkdir()
    files = {}
    arms = []
    geometry = {(c["source"], c["phase"], c["pixfrac"]): c["geometry"] for c in oracle["cases"]}
    for row in rows:
        meta = {k: v for k, v in row.items() if k not in ("values", "weights")}
        case = cases[(row["source"], row["phase"], row["pixfrac"])]
        need(meta["geometry"] == geometry[(row["source"], row["phase"], row["pixfrac"])], "ORACLE_GRID")
        label = f"{row['label']}.xisf"
        source = f"{row['source']}/{label}"
        xdrz = case["sidecars"][row["mode"]][row["label"]]
        for name, suffix in ((source, ".xisf"), (xdrz, ".xdrz")):
            parts = name.split("/")
            need(len(parts) == 2 and parts[0] == row["source"]
                 and parts[0] in ("j8dj01xgq", "j8dj01xiq")
                 and parts[1] not in ("", ".", "..")
                 and not any(token in parts[1] for token in ("\\", ":", "\x00"))
                 and parts[1].endswith(suffix), "STAGED_NAME")
        checked(originals[source], row["sourceSha256"])
        checked(originals[xdrz], row["xdrzSha256"])
        image_path = assets / source
        sidecar_path = assets / xdrz
        image_path.parent.mkdir(exist_ok=True)
        for name, target, content in (
            (source, image_path, originals[source]),
            (xdrz, sidecar_path, patch_source(originals[xdrz], label, image_path.as_posix())),
        ):
            if name not in files:
                write_once(target, content)
                files[name] = {"originalSha256": digest(originals[name]), "stagedSha256": digest(content)}
            else:
                need(target.read_bytes() == content, "STAGED_REPEAT_MISMATCH")
        arms.append(dict(row=meta, sidecar=sidecar_path.as_posix(), inputImage=image_path.as_posix(),
                         stagedSha256=files[xdrz]["stagedSha256"]))
    plan = dict(build=1719, archiveSha256=INPUTS, planSha256=PLAN, oracleSha256=ORACLE, witness=witness,
                witnessSha256=witness_pin, arms=arms, output=(scratch / "receipt.json").as_posix())
    plan_raw = encode(plan)
    template = (HERE / "cattura.js").read_bytes()
    need(template.count(b"__BOUND_PLAN__") == 1, "PLAN_TEMPLATE")
    write_once(scratch / "plan.json", plan_raw)
    write_once(scratch / "entry.js", template.replace(b"__BOUND_PLAN__", plan_raw))
    write_once(scratch / "fixtures.json", encode(rows))
    return files, witness_pin


def simulate(node, scratch, name, expected_success=True):
    run = subprocess.run([node, str(HERE / "simula.cjs"), str(scratch), name],
                         capture_output=True, timeout=16, text=True, encoding="utf-8")
    if not expected_success:
        need(run.returncode != 0 and "AssertionError" in run.stderr, "ALTERED_SIDECAR_ACCEPTED")
        need(not (scratch / "receipt.json").exists(), "ALTERED_SIDECAR_RECEIPT")
        return {"scenario": name, "rejected": True}
    need(run.returncode == 0, f"{name}: {run.stderr}")
    return json.loads(run.stdout)


def main():
    node, evaluator, archive, scratch_parent, report = sys.argv[1:]
    evaluator = Path(evaluator)
    checked(evaluator.read_bytes(), EVALUATOR)
    compare = runpy.run_path(str(evaluator))
    reference = compare["load_reference"]()
    source_plan, originals = inputs(Path(archive), compare["decode"])
    rows = compare["mock"](reference)["observations"]
    with tempfile.TemporaryDirectory(prefix="bkl046-n11b-replica-", dir=scratch_parent) as name:
        scratch = Path(name)
        files, witness_pin = stage(scratch, source_plan, originals, reference, rows)
        out = scratch / "receipt.json"
        scenarios = [simulate(node, scratch, case) for case in (
            "noReplicaFlag", "invalidWitness", "wrongOrigin", "wrongBuild", "foreignWindow",
            "badGeometry", "duplicateWindow", "missingWindow", "integrationFailed", "zeroWeights",
            "receiptCollision",
        )]
        out.unlink()
        plan = json.loads((scratch / "plan.json").read_bytes())
        sidecar = Path(plan["arms"][0]["sidecar"])
        before = sidecar.read_bytes()
        sidecar.write_bytes(before + b" ")
        scenarios.append(simulate(node, scratch, "alteredSidecar", False))
        sidecar.write_bytes(before)

        scenarios.append(simulate(node, scratch, "badSample"))
        negative = out.read_bytes()
        try:
            compare["compare_packet"](negative, digest(negative), witness_pin, reference, "REPLICA")
        except ValueError as error:
            need(str(error) == "CAPTURE_SAMPLES_DIFFER", str(error))
            scenarios[-1]["evaluatorRejected"] = str(error)
        else:
            raise ValueError("ALTERED_SAMPLES_ACCEPTED")
        out.unlink()
        scenarios.append(simulate(node, scratch, "success"))
        raw = out.read_bytes()
        result = compare["compare_packet"](raw, digest(raw), witness_pin, reference, "REPLICA")
        for file, binding in files.items():
            checked((scratch / "assets" / file).read_bytes(), binding["stagedSha256"])
        try:
            compare["compare_packet"](raw, digest(raw), witness_pin, reference, "NATIVE_CAPTURE")
        except ValueError as error:
            need(str(error) == "CAPTURE_SCOPE", str(error))
        else:
            raise ValueError("SIMULATION_ACCEPTED_AS_NATIVE")

    report_data = dict(archiveSha256=INPUTS, planSha256=PLAN, oracleSha256=ORACLE, evaluatorSha256=EVALUATOR,
                       replicaReceiptSha256=digest(raw), syntheticWitnessSha256=witness_pin,
                       capturedArms=len(rows), sampledPixels=sum(len(row["pixels"]) for row in rows),
                       originals={key: item["originalSha256"] for key, item in files.items()}, scenarios=scenarios,
                       stagedSourcePathsReadBack=True, replicaRejectedAsNative=True, comparison=result,
                       nativeExecutions=0, admissionRequested=False)
    write_once(Path(report), (json.dumps(report_data, indent=2, sort_keys=True) + "\n").encode())
    print(json.dumps({key: report_data[key] for key in ("capturedArms", "sampledPixels", "nativeExecutions")}))


if __name__ == "__main__":
    main()