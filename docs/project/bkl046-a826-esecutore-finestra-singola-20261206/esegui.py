"""Execute one accepted A826 OH package in its own output directory."""
from argparse import ArgumentParser
from datetime import datetime, timezone
from hashlib import file_digest, sha256
import json
from pathlib import Path
import subprocess

VERIFIER_SHA = "1782aff9c3be0f61c6238514a8ad60cf40690fa6bad97f6b4b48c4504cfe6c22"
ESOREX = "/usr/bin/esorex"
RECIPE_DIR = "/usr/lib/x86_64-linux-gnu/cpl/plugins/muse-2.8.7"


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def utc():
    return datetime.now(timezone.utc).isoformat()


def verifier(path):
    code = path.read_bytes()
    if sha256(code).hexdigest() != VERIFIER_SHA:
        raise ValueError("INPUT_VERIFIER_DIGEST_DIFFERS")
    bindings = {"__name__": "a826_input_verifier"}
    exec(compile(code, str(path), "exec"), bindings)
    return bindings["verify_package"], bindings["verify_runtime"]


def fits_product(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"PRODUCT_MISSING_OR_NOT_ORDINARY {path.name}")
    with path.open("rb") as stream:
        first = stream.read(80)
        stream.seek(0, 2)
        size = stream.tell()
        if (size < 5760 or size % 2880 or first[:10] != b"SIMPLE  = "
                or first[10:30].strip() != b"T"):
            raise ValueError(f"PRODUCT_FITS_FRAMING_DIFFERS {path.name}")
        stream.seek(0)
        return {"bytes": size, "sha256": file_digest(stream, "sha256").hexdigest()}


def execute(package, receipt_sha, stage, output, verify_package, verify_runtime):
    package = package.resolve(strict=True)
    if any(c.isspace() for c in str(package)):
        raise ValueError("PACKAGE_PATH_CONTAINS_WHITESPACE")
    output = output.parent.resolve(strict=True) / output.name
    if output == package or package in output.parents:
        raise ValueError("OUTPUT_INSIDE_INPUT_PACKAGE")
    verified = verify_package(package, receipt_sha, stage)
    raw_receipt = (package / "consegna-finestra.json").read_bytes()
    if sha256(raw_receipt).hexdigest() != receipt_sha:
        raise ValueError("PACKAGE_RECEIPT_CHANGED_AFTER_VERIFY")
    receipt = json.loads(raw_receipt)
    runtime = verify_runtime()

    output.mkdir()
    home = output / "home"
    home.mkdir()
    product_dir = output / "products"
    product_dir.mkdir()
    sof = output / "execution.sof"
    sof.write_text(
        f"{package / 'reduced-window.fits'} PIXTABLE_OBJECT\n"
        f"{package / 'output-wcs.fits'} OUTPUT_WCS\n", encoding="utf-8", newline="\n"
    )
    command = [ESOREX, "--time", "--suppress-prefix", "--suppress-link",
               f"--recipe-dir={RECIPE_DIR}", f"--output-dir={product_dir}",
               verified["recipe"], *verified["recipeOptions"], str(sof)]
    env = {"HOME": str(home), "PATH": "/usr/bin:/bin", "LC_ALL": "C", "OMP_NUM_THREADS": "2"}
    log = output / "execution.log"
    evidence = {
        "schema": "BKL046_A826_POSE_WINDOW_EXECUTION_V1",
        "stage": stage, "pose": receipt["pose"], "packageReceiptSha256": receipt_sha,
        "packageVerifierSha256": VERIFIER_SHA, "runtime": runtime,
        "archiveReceiptSha256": receipt["archiveReceiptSha256"],
        "fullComparisonSha256": receipt["fullComparisonSha256"],
        "fullCubeSha256": receipt["fullCubeSha256"],
        "reducedTableSha256": receipt["reducedTableSha256"],
        "inputMembers": {
            "consegna-finestra.json": receipt_sha, "window.sof": receipt["sofSha256"],
            "output-wcs.fits": receipt["wcs"]["sha256"],
            "reduced-window.fits": receipt["windowTableSha256"],
            "window-table.json": receipt["windowTableReportSha256"],
        },
        "command": command, "env": env, "executionSofSha256": digest(sof),
        "startedUtc": utc(), "exitCode": None, "packageReverified": False,
        "products": {}, "scientificEquivalenceVerified": False,
    }
    try:
        if digest(Path(ESOREX)) != runtime["esorexSha256"]:
            raise ValueError("ESOREX_CHANGED_AFTER_VERIFY")
        with log.open("xb") as stream:
            result = subprocess.run(command, cwd=output, env=env, stdin=subprocess.DEVNULL,
                                    stdout=stream, stderr=subprocess.STDOUT, check=False)
        evidence["exitCode"] = result.returncode
        if verify_package(package, receipt_sha, stage) != verified:
            raise ValueError("PACKAGE_VERIFICATION_CHANGED")
        evidence["packageReverified"] = True
        if result.returncode:
            raise ValueError("RECIPE_EXIT_NONZERO")
        products = {"DATACUBE_FINAL.fits": fits_product(product_dir / "DATACUBE_FINAL.fits")}
        for image in sorted(product_dir.glob("IMAGE_FOV_*.fits")):
            products[image.name] = fits_product(image)
        evidence["products"] = products
        evidence["status"] = "PRODUCTS_READY_FOR_COMPARISON"
    except (OSError, ValueError, KeyError) as error:
        evidence["status"] = "FAILED"
        evidence["error"] = str(error)
    evidence["finishedUtc"] = utc()
    evidence["log"] = {"bytes": log.stat().st_size, "sha256": digest(log)} if log.is_file() else None
    with (output / "execution.json").open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(evidence, stream, indent=2, allow_nan=False)
        stream.write("\n")
    return evidence


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("input_verifier", type=Path)
    parser.add_argument("package", type=Path)
    parser.add_argument("receipt_sha256")
    parser.add_argument("stage")
    parser.add_argument("unused_output", type=Path)
    args = parser.parse_args()
    evidence = execute(args.package, args.receipt_sha256, args.stage, args.unused_output,
                       *verifier(args.input_verifier))
    print(json.dumps({"status": evidence["status"], "exitCode": evidence["exitCode"]}))
    return int(evidence["status"] != "PRODUCTS_READY_FOR_COMPARISON")


if __name__ == "__main__":
    raise SystemExit(main())
