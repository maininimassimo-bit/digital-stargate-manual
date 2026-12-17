"""Offline exercise of the wrapper with its real package verifier."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest.mock import patch

import esegui


def write_json(path, value):
    path.write_text(json.dumps(value), encoding="utf-8")


def make_package(root, stage):
    root.mkdir()
    content = {
        "reduced-window.fits": b"synthetic table",
        "output-wcs.fits": b"synthetic WCS",
        "window.sof": b"reduced-window.fits PIXTABLE_OBJECT\noutput-wcs.fits OUTPUT_WCS\n",
    }
    for name, value in content.items():
        (root / name).write_bytes(value)
    hashes = {name: esegui.digest(root / name) for name in content}
    hashes["source"] = sha256(b"synthetic uncut input").hexdigest()
    paths = ["99.375", "118.125"]
    write_json(root / "window-table.json", {
        "coordinateUnit": "rad", "selectedRows": 19, "outputSha256": hashes["reduced-window.fits"],
        "inputSha256": hashes["source"], "requestedAngstrom": [float(x) for x in paths],
    })
    write_json(root / "consegna-finestra.json", {
        "schema": "BKL046_A826_POSE_WINDOW_PACKAGE_V1", "recipeExecuted": False,
        "scientificEquivalenceVerified": False, "pose": 1, "stage": stage,
        "archiveReceiptSha256": "1" * 64, "fullComparisonSha256": "2" * 64,
        "fullCubeSha256": "3" * 64, "reducedTableSha256": hashes["source"],
        "windowTableSha256": hashes["reduced-window.fits"], "windowTableRows": 19,
        "windowTableReportSha256": esegui.digest(root / "window-table.json"),
        "sofSha256": hashes["window.sof"], "recipe": "muse_scipost_make_cube",
        "recipeOptions": ["--resample=drizzle", "--crtype=median", "--crsigma=15", "--rc=1.25",
                          "--ld=1", "--dlambda=1.25", "--pixfrac=0.8,0.8", "--format=Cube",
                          "--lambdamin=99.375", "--lambdamax=118.125"],
        "wcs": {"sha256": hashes["output-wcs.fits"], "inputWindowAngstrom": paths,
                "centersAngstrom": [str(102.5 + 1.25 * i) for i in range(11)]},
    })
    return esegui.digest(root / "consegna-finestra.json")


def run_case(root, scenario, verify_input):
    case = root / scenario
    case.mkdir()
    package, output = case / "package", case / "result"
    stage = "MUSE.2014-08-19T09:10:05.503_pst"
    receipt = make_package(package, stage)
    exe = case / "synthetic-esorex"
    exe.write_bytes(b"fixture executable, never started")
    fits = b"SIMPLE  = " + b"T".rjust(20) + b" " * (5760 - 30)

    def fake_run(command, **kwargs):
        assert kwargs["cwd"] == output.resolve()
        assert kwargs["env"]["OMP_NUM_THREADS"] == "2"
        assert "--format=Cube" in command
        assert command[command.index("muse_scipost_make_cube") - 1] == f"--output-dir={kwargs['cwd'] / 'products'}"
        assert (output / "execution.sof").read_text(encoding="utf-8").splitlines() == [
            f"{package.resolve() / 'reduced-window.fits'} PIXTABLE_OBJECT",
            f"{package.resolve() / 'output-wcs.fits'} OUTPUT_WCS",
        ]
        kwargs["stdout"].write(b"simulated EsoRex output\n")
        if scenario == "mutated":
            (package / "reduced-window.fits").write_bytes(b"change after execution")
        if scenario != "missing":
            product = b"invalid FITS" if scenario == "truncated" else fits
            (output / "products" / "DATACUBE_FINAL.fits").write_bytes(product)
        if scenario == "accepted":
            (output / "products" / "IMAGE_FOV_0001.fits").write_bytes(fits)
        return subprocess.CompletedProcess(command, 7 if scenario == "nonzero" else 0)

    def runtime():
        fingerprint = "0" * 64 if scenario == "changedExecutable" else esegui.digest(exe)
        return {"esorexSha256": fingerprint}

    with patch.object(esegui, "ESOREX", str(exe)), patch.object(esegui.subprocess, "run", fake_run):
        report = esegui.execute(package, receipt, stage, output, verify_input, runtime)
        try:
            esegui.execute(package, receipt, stage, output, verify_input, runtime)
        except (FileExistsError, ValueError):
            pass
        else:
            raise AssertionError("existing or altered package allowed in second execution")
    assert report == json.loads((output / "execution.json").read_bytes())
    assert report["scientificEquivalenceVerified"] is False
    if scenario == "accepted":
        assert report["packageReverified"] and report["exitCode"] == 0
        assert set(report["products"]) == {"DATACUBE_FINAL.fits", "IMAGE_FOV_0001.fits"}
        assert report["products"]["DATACUBE_FINAL.fits"]["sha256"] == sha256(fits).hexdigest()
        assert report["log"]["sha256"] == sha256(b"simulated EsoRex output\n").hexdigest()
        assert report["status"] == "PRODUCTS_READY_FOR_COMPARISON"
    else:
        errors = {
            "nonzero": "RECIPE_EXIT_NONZERO", "missing": "PRODUCT_MISSING_OR_NOT_ORDINARY",
            "truncated": "PRODUCT_FITS_FRAMING_DIFFERS", "mutated": "PACKAGE_MEMBER_DIGEST_DIFFERS",
            "changedExecutable": "ESOREX_CHANGED_AFTER_VERIFY",
        }
        assert report["status"] == "FAILED" and report["error"].startswith(errors[scenario])
        assert report["products"] == {}
    return {"scenario": scenario, "status": report["status"], "error": report.get("error")}


if __name__ == "__main__":
    import sys

    verify_input, _ = esegui.verifier(Path(sys.argv[1]))
    with TemporaryDirectory(dir=Path.cwd()) as temp:
        cases = ["accepted", "nonzero", "missing", "truncated", "mutated", "changedExecutable"]
        reports = [run_case(Path(temp), scenario, verify_input) for scenario in cases]
    print(json.dumps({"cases": reports, "synthetic": True, "recipeExecuted": False}, indent=2))
