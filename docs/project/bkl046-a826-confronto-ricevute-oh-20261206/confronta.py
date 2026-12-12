"""Bind the A826 window execution to the archived full pose and compare the five OH planes."""
from argparse import ArgumentParser
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys

INPUT_VERIFIER = "1782aff9c3be0f61c6238514a8ad60cf40690fa6bad97f6b4b48c4504cfe6c22"
COMPARATOR = "3e249822ee9642b1476a3db75dd23c4a246de63fafeafe81c6536d4134a2af62"
CUBE = "DATACUBE_FINAL.fits"
TABLE = "PIXTABLE_REDUCED_0001.fits"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def ordinary(root, name):
    file = root / name
    require(file.is_file() and file.resolve() == file, f"NOT_ORDINARY {name}")
    return file


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def read_pinned(path, expected):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == expected, f"DIGEST_DIFFERS {path.name}")
    return raw


def function(path, expected, key):
    namespace = {"__name__": "a826_verified_dependency"}
    exec(compile(read_pinned(path, expected), str(path), "exec"), namespace)
    return namespace[key]


def check_file(path, entry):
    require(path.stat().st_size == entry["bytes"] and digest(path) == entry["sha256"],
            f"PRODUCT_DIFFERS {path.name}")


def evaluate(archive, package, output, baseline_path, execution_sha, package_sha, archive_sha,
             stage, verify_package, compare, fits, np):
    archive, package, output = (p.resolve(strict=True) for p in (archive, package, output))
    verified = verify_package(package, package_sha, stage)
    plan = json.loads(read_pinned(ordinary(package, "consegna-finestra.json"), package_sha))
    execution = json.loads(read_pinned(ordinary(output, "execution.json"), execution_sha))
    o = json.loads(read_pinned(ordinary(archive, "riscontro-scipost.json"), archive_sha))
    require(o["stage"] == stage and o["archiveContentVerified"] is True and
            o["verifiedInputIfus"] == 24 and o["counterDelta"]["oom_kill"] == 0,
            "FULL_ARCHIVE_INVALID")
    require(execution["schema"] == "BKL046_A826_POSE_WINDOW_EXECUTION_V1"
            and execution["stage"] == stage and execution["pose"] == plan["pose"]
            and execution["status"] == "PRODUCTS_READY_FOR_COMPARISON"
            and type(execution["exitCode"]) is int and execution["exitCode"] == 0
            and execution["packageReverified"] is True
            and execution["packageVerifierSha256"] == INPUT_VERIFIER, "WINDOW_EXECUTION_INVALID")
    expected_links = {
        "archiveReceiptSha256": archive_sha, "fullComparisonSha256": plan["fullComparisonSha256"],
        "fullCubeSha256": o["products"][CUBE]["sha256"], "reducedTableSha256": o["products"][TABLE]["sha256"],
    }
    require(all(plan[k] == execution[k] == v for k, v in expected_links.items())
            and execution["packageReceiptSha256"] == package_sha, "EXECUTION_LINEAGE_DIFFERS")
    baseline = json.loads(read_pinned(baseline_path, expected_links["fullComparisonSha256"]))
    require(baseline["stage"] == stage and baseline["archiveReceiptSha256"] == archive_sha and
            baseline["candidateSha256"] == expected_links["fullCubeSha256"], "FULL_COMPARISON_LINEAGE_DIFFERS")
    members = {
        "consegna-finestra.json": package_sha, "window.sof": plan["sofSha256"],
        "output-wcs.fits": plan["wcs"]["sha256"], "reduced-window.fits": plan["windowTableSha256"],
        "window-table.json": plan["windowTableReportSha256"],
    }
    require(execution["inputMembers"] == members and
            execution["command"][execution["command"].index(verified["recipe"])+1:-1] == verified["recipeOptions"],
            "EXECUTION_INPUTS_OR_OPTIONS_DIFFER")
    check_file(ordinary(output, "execution.log"), execution["log"])
    require(digest(ordinary(output, "execution.sof")) == execution["executionSofSha256"], "EXECUTION_SOF_DIFFERS")
    full = ordinary(archive, CUBE)
    window = ordinary(output, "products/" + CUBE)
    check_file(full, o["products"][CUBE])
    check_file(ordinary(archive, TABLE), o["products"][TABLE])
    check_file(window, execution["products"][CUBE])
    comparison = compare(full, window, fits, np)
    frozen_centers = [float(x) for x in plan["wcs"]["centersAngstrom"]][3:8]
    require(np.allclose(comparison["requestedFiveCentersAngstrom"], frozen_centers, rtol=0, atol=1e-9)
            and comparison["directSourcePlaneIndexes"] == plan["wcs"]["selectedFullZeroBasedPlanes"][3:8],
            "COMPARED_PLANES_DIFFER_FROM_FROZEN_PACKAGE")
    exact = comparison["dataStatAndSupportExactlyEqual"] and comparison["dqExactWhenPresent"] is not False
    return {
        "schema": "BKL046_A826_POSE_WINDOW_PAIRED_COMPARISON_V1", "stage": stage,
        "packageReceiptSha256": package_sha, "executionReceiptSha256": execution_sha,
        **expected_links, "windowCubeSha256": execution["products"][CUBE]["sha256"],
        "archiveReducedTableBytesReverified": True, "windowPackageReverified": True,
        "comparatorSha256": COMPARATOR, "status": "EXACT_FIVE_CHANNELS" if exact else "PAIRED_OUTPUTS_DIFFER",
        "comparison": comparison, "scientificClosure": False,
    }


def main():
    parser = ArgumentParser(description=__doc__)
    for name in ("runtime", "input_verifier", "comparator", "archive", "package", "execution", "baseline", "report"):
        parser.add_argument(name, type=Path)
    for name in ("execution-sha256", "package-sha256", "archive-sha256", "stage"):
        parser.add_argument("--"+name, required=True)
    arg = parser.parse_args()
    sys.path.insert(0, str(arg.runtime))
    import numpy as np
    from astropy.io import fits

    report = evaluate(arg.archive, arg.package, arg.execution, arg.baseline, arg.execution_sha256,
                      arg.package_sha256, arg.archive_sha256, arg.stage,
                      function(arg.input_verifier, INPUT_VERIFIER, "verify_package"),
                      function(arg.comparator, COMPARATOR, "compare"), fits, np)
    with arg.report.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
