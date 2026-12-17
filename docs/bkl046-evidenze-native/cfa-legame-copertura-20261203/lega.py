import argparse
import hashlib
import json
from pathlib import Path
import re
import stat


PJSR = "a9efb55d824d9b729b5ea7016b2450e205be68c80b28a19471bf7e3ee1e9ff4a"
PIXINSIGHT = "76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943"
COMPARATOR = "26c7a2c844cb03f258e44c6dca7cdd94f15f4089cd9545644a4c3c708c143649"
STAGE_SCHEMA = "BKL046_CFA_SQUARE_DROP_STAGING_V1"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_checked(path, pin):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or getattr(info, "st_file_attributes", 0) & 1024:
        raise ValueError(f"Not an ordinary file: {path.name}")
    raw = path.read_bytes()
    if sha(raw) != pin:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate manifest key: {key}")
        result[key] = value
    return result


def emit(path, raw):
    with path.open("xb") as file:
        file.write(raw)


def prepare(stage, stage_pin, body, pixinsight, comparator):
    stage = stage.absolute()
    if stage.resolve(strict=True) != stage:
        raise ValueError("Noncanonical stage directory")
    manifest = json.loads(read_checked(stage / "stage-manifest.json", stage_pin), object_pairs_hook=unique)
    if (manifest["schema"] != STAGE_SCHEMA or manifest["stageRoot"] != stage.as_posix()
            or manifest["comparatorSha256"] != COMPARATOR or len(manifest["sha256"]) != 329):
        raise ValueError("Stage manifest scope differs")
    for relative, wanted in manifest["sha256"].items():
        if relative != "reference.json" and not re.fullmatch(r"(RGGB|GRBG|GBRG|BGGR)/frame-\d\d-[a-z-]+\.(fits|xdrz)", relative):
            raise ValueError(f"Unexpected staged member: {relative}")
        path = stage / relative
        if path.resolve(strict=True) != path:
            raise ValueError(f"Noncanonical staged member: {relative}")
        read_checked(path, wanted)
    pjsr = read_checked(body, PJSR)
    read_checked(pixinsight, PIXINSIGHT)
    read_checked(comparator, COMPARATOR)

    for name in ("products","entry.js","launch-intent.json"):
        if (stage/name).exists():
            raise ValueError(f"Stage already has prepared outputs: {name}")
    products = stage/"products"
    receipt = products/"receipt.json"
    payload = dict(stage=manifest, stageSha256=stage_pin, products=products.as_posix(), receipt=receipt.as_posix())
    metadata = json.dumps(payload, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
    footer = """
(function () {
   var binding = __BINDING_JSON__;
   if (CoreApplication.versionBuild !== 1719 || ImageWindow.windows.length !== 0)
      throw new Error("Unexpected build or work area");
   if (File.exists(binding.receipt))
      throw new Error("Receipt already exists");
   var report = {stageSha256: binding.stageSha256, build: CoreApplication.versionBuild,
                 cases: [], complete: false};
   try {
      report.cases = runCoverageBatch(binding.stage, binding.products);
      report.complete = report.cases.length === 20;
   } catch (error) {
      report.error = String(error);
   }
   File.writeTextFile(binding.receipt, JSON.stringify(report));
   if (!report.complete)
      throw new Error("Coverage batch incomplete");
})();
"""
    script = b"#engine v8\n" + pjsr + footer.replace("__BINDING_JSON__", metadata).encode()
    intent = dict(schema="BKL046_CFA_COVERAGE_REVIEW_CANDIDATE_V1",
                  stageManifestSha256=stage_pin, entrySha256=sha(script), pixInsightSha256=PIXINSIGHT,
                  pjsrSha256=PJSR, comparatorSha256=COMPARATOR, productionAdmissionRequested=False,
                  pixInsightStarted=False)
    products.mkdir()
    for case in manifest["cases"]:
        pattern, arm = case["pattern"], case["arm"]
        if pattern not in ("RGGB","GRBG","GBRG","BGGR") or arm not in ("distinct","repeated","weighted","matching","nonmatching"):
            raise ValueError("Unexpected product directory")
        (products/pattern/arm).mkdir(parents=True)
    emit(stage/"entry.js", script)
    emit(stage/"launch-intent.json", (json.dumps(intent, indent=2) + "\n").encode())
    read_checked(stage/"entry.js", intent["entrySha256"])
    return intent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", type=Path)
    parser.add_argument("stage_pin")
    parser.add_argument("body", type=Path)
    parser.add_argument("pixinsight", type=Path)
    parser.add_argument("comparator", type=Path)
    args = parser.parse_args()
    print(json.dumps(prepare(args.stage, args.stage_pin, args.body, args.pixinsight, args.comparator)))


if __name__ == "__main__":
    main()
