"""Extract exact Gaia XP rows from the verified NGSL cohort partitions."""
import csv
from concurrent.futures import ThreadPoolExecutor
import gzip
from hashlib import file_digest, sha256
import json
from math import isfinite
from pathlib import Path
import re

INDEX_SHA256 = "c97bc2f525b45f50102ac5deafa59ea92ade66fa840697710bbe1182b874e13e"
BANDS = ("bp", "rp")
FIELDS = ("basis_function_id", "n_parameters", "coefficients", "coefficient_errors",
          "coefficient_correlations", "standard_deviation")


def publish(path, data):
    if not path.exists():
        temp = path.with_suffix(path.suffix + ".tmp")
        with temp.open("xb") as stream:
            stream.write(data)
        temp.rename(path)
    if path.read_bytes() != data:
        raise ValueError(f"Readback differs: {path.name}")


def validate_band(row, band):
    def field(name):
        return row[f"{band}_{name}"]

    n = int(field("n_parameters"))
    basis = int(field("basis_function_id"))
    deviation = float(field("standard_deviation"))
    coeff = json.loads(field("coefficients"))
    errors = json.loads(field("coefficient_errors"))
    correlations = json.loads(field("coefficient_correlations"))
    if n != 55 or basis < 1 or not isfinite(deviation) or deviation <= 0:
        raise ValueError(f"Invalid band metadata: {band}")
    if len(coeff) != n or len(errors) != n or len(correlations) != n*(n-1)//2:
        raise ValueError(f"Invalid array lengths: {band}")
    if (not all(isfinite(x) for x in coeff) or not all(isfinite(x) and x > 0 for x in errors)
            or not all(isfinite(x) and abs(x) <= 1 for x in correlations)):
        raise ValueError(f"Invalid coefficients, errors or correlations: {band}")
    return {"basisId": basis, "coefficients": n, "packedCorrelations": len(correlations)}


def extract(path, source_id):
    prefix = source_id.encode("ascii") + b","
    with gzip.open(path, "rb") as stream:
        header = next(line for line in stream if not line.startswith(b"#"))
        columns = next(csv.reader([header.decode("ascii")]))
        required = {f"{band}_{field}" for band in BANDS for field in FIELDS}
        if columns[:2] != ["source_id", "solution_id"] or len(set(columns)) != len(columns) or not required.issubset(columns):
            raise ValueError(f"Unexpected columns: {path.name}")
        match = None
        for line in stream:
            if line.startswith(prefix):
                if match is not None:
                    raise ValueError(f"Duplicate source: {source_id}")
                match = line
    if match is None:
        raise ValueError(f"Source absent: {source_id}")
    row = dict(zip(columns, next(csv.reader([match.decode("ascii")])), strict=True))
    if row["source_id"] != source_id or not row["solution_id"].isdigit():
        raise ValueError(f"Unexpected source or solution ID: {source_id}")
    return header, match, row["solution_id"], {band: validate_band(row, band) for band in BANDS}


def run(root, target, objects):
    source = target["sourceId"]
    expected = target["partition"]
    filename = Path(expected["key"]).name
    record = objects[filename]
    path = root / filename
    if not re.fullmatch(r"[0-9a-f]{64}", record["sha256"]):
        raise ValueError(f"Malformed archive digest: {filename}")
    if record["bytes"] != expected["bytes"] or record["eTag"] != expected["eTag"] or path.stat().st_size != expected["bytes"]:
        raise ValueError(f"Archive metadata differs: {filename}")
    with path.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != record["sha256"]:
            raise ValueError(f"Archive digest differs: {filename}")
    header, row, solution, bands = extract(path, source)
    leaf = f"{source}-continuous-row.csv"
    data = header + row
    publish(root / leaf, data)
    return {
        "target": target["target"], "sourceId": source, "solutionId": solution, "bands": bands,
        "catalogueSha256": record["sha256"], "originalRowSha256": sha256(row).hexdigest(),
        "csv": leaf, "csvSha256": sha256(data).hexdigest(),
    }


def main():
    root = Path(__file__).resolve().parent
    index = (root / "indice-partizioni.json").read_bytes()
    acquisition = (root / "archivi-cdn-verificati.json").read_bytes()
    if sha256(index).hexdigest() != INDEX_SHA256:
        raise ValueError("Pinned index differs")
    result = json.loads(acquisition)
    targets = json.loads(index)["targets"]
    objects = {row["file"]: row for row in result["objects"]}
    if (result["indexSha256"] != INDEX_SHA256
            or len(targets) != 9 or len({t["sourceId"] for t in targets}) != 9
            or len(objects) != len(result["objects"])
            or objects.keys() != {Path(t["partition"]["key"]).name for t in targets}):
        raise ValueError("Acquisition receipt does not match cohort")
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [pool.submit(run, root, target, objects) for target in targets]
        extracted = [job.result() for job in jobs]
    receipt = {"schema": "BKL046-GaiaXP-NGSL-continuous-ingress-v1",
               "archiveReceiptSha256": sha256(acquisition).hexdigest(), "targets": extracted,
               "scientificClosures": 0}
    out = (json.dumps(receipt, sort_keys=True, indent=2) + "\n").encode()
    publish(root / "riscontro-coefficienti.json", out)
    print(json.dumps({"targets": len(extracted), "sha256": sha256(out).hexdigest()}))


if __name__ == "__main__":
    main()
