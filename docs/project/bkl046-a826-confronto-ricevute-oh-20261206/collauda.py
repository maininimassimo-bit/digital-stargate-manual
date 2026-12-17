"""Offline comparison with synthetic FITS and pinned real comparators."""
import json
from pathlib import Path
import runpy
import sys
import tempfile

import confronta as chain


def write(path, value):
    path.write_text(json.dumps(value), encoding="utf-8")
    return chain.digest(path)


def exercise(root, runtime, receiver, comparison, fixture):
    sys.path[:0] = [str(runtime), str(fixture.parent)]
    import numpy as np
    from astropy.io import fits
    make_package = runpy.run_path(str(fixture))["make_package"]
    v = chain.function(receiver, chain.INPUT_VERIFIER, "verify_package")
    c = chain.function(comparison, chain.COMPARATOR, "compare")
    archive, package, output = (root / name for name in ("archive", "package", "execution"))
    archive.mkdir()
    (output / "products").mkdir(parents=True)
    stage = "MUSE.2014-08-19T09:10:05.503_pst"
    make_package(package, stage)
    data = np.arange(21*3*4, dtype=np.float32).reshape(21,3,4)
    variance = np.ones_like(data)
    dq = np.zeros_like(data, dtype=np.int16)

    def cube(path, selection, first, flags, flux):
        h = fits.Header({
            "CTYPE1":"RA---TAN","CTYPE2":"DEC--TAN","CTYPE3":"AWAV",
            "CUNIT1":"deg","CUNIT2":"deg","CUNIT3":"Angstrom",
            "CRPIX1":2.5,"CRPIX2":1.5,"CRPIX3":1.0,
            "CRVAL1":84.6,"CRVAL2":-69.15,"CRVAL3":first,
            "CD1_1":-.000055555555555555,"CD2_2":.000055555555555555,"CD3_3":1.25,
            "CD1_2":0.0,"CD2_1":0.0,"CD1_3":0.0,"CD2_3":0.0,"CD3_1":0.0,"CD3_2":0.0,
            "BUNIT":"arbitrary",
        })
        fits.HDUList([fits.PrimaryHDU(), fits.ImageHDU(flux[selection], h, name="DATA"),
                      fits.ImageHDU(variance[selection], h, name="STAT"),
                      fits.ImageHDU(flags[selection], h, name="DQ")]).writeto(path, overwrite=True)

    def entry(p):
        return {"bytes": p.stat().st_size, "sha256": chain.digest(p)}

    full_cube = archive / chain.CUBE
    window_cube = output / "products" / chain.CUBE
    cube(full_cube, slice(None), 96.25, dq, data)
    cube(window_cube, slice(5,16), 102.5, dq, data)
    table = archive / chain.TABLE
    table.write_bytes(b"synthetic uncut input")
    archive_sha = write(archive / "riscontro-scipost.json", {
        "stage": stage, "archiveContentVerified": True, "verifiedInputIfus": 24, "counterDelta": {"oom_kill": 0},
        "products": {p.name: entry(p) for p in (table, full_cube)},
    })
    baseline = root / "baseline.json"
    baseline_sha = write(baseline, {"stage": stage, "archiveReceiptSha256": archive_sha,
                                    "candidateSha256": chain.digest(full_cube)})
    receipt_path = package / "consegna-finestra.json"
    receipt = json.loads(receipt_path.read_bytes())
    lineage = {"archiveReceiptSha256": archive_sha, "fullComparisonSha256": baseline_sha,
               "fullCubeSha256": chain.digest(full_cube), "reducedTableSha256": chain.digest(table)}
    receipt.update(lineage)
    receipt["wcs"]["selectedFullZeroBasedPlanes"] = list(range(5,16))
    package_sha = write(receipt_path, receipt)
    for name in ("execution.sof","execution.log"):
        (output / name).write_bytes(b"simulated execution\n")
    evidence = {
        **lineage, "schema": "BKL046_A826_POSE_WINDOW_EXECUTION_V1", "stage": stage, "pose": 1,
        "packageReceiptSha256": package_sha, "packageVerifierSha256": chain.INPUT_VERIFIER,
        "status": "PRODUCTS_READY_FOR_COMPARISON", "exitCode": 0, "packageReverified": True,
        "inputMembers": {p.name: chain.digest(p) for p in package.iterdir()},
        "command": ["esorex", receipt["recipe"], *receipt["recipeOptions"], "execution.sof"],
        "log": entry(output / "execution.log"), "executionSofSha256": chain.digest(output / "execution.sof"),
        "products": {chain.CUBE: entry(window_cube)},
    }
    execution_file = output / "execution.json"

    def evaluate():
        execution_sha = write(execution_file, evidence)
        return chain.evaluate(archive, package, output, baseline, execution_sha, package_sha, archive_sha,
                              stage, v, c, fits, np)

    checks = {}
    ok = evaluate()
    assert ok["status"] == "EXACT_FIVE_CHANNELS" and ok["scientificClosure"] is False
    checks["exactFivePlanes"] = True

    def reject(expected):
        try:
            evaluate()
        except ValueError as exc:
            assert str(exc).startswith(expected), str(exc)
            checks[expected] = True
        else:
            raise AssertionError(expected)

    evidence["fullCubeSha256"] = "0"*64
    reject("EXECUTION_LINEAGE_DIFFERS")
    evidence.update(lineage)
    (output / "execution.log").write_bytes(b"modified")
    reject("PRODUCT_DIFFERS execution.log")
    (output / "execution.log").write_bytes(b"simulated execution\n")
    table.write_bytes(b"unexpected original")
    reject("PRODUCT_DIFFERS PIXTABLE_REDUCED_0001.fits")
    table.write_bytes(b"synthetic uncut input")

    dq[8,1,1] = 3
    cube(window_cube, slice(5,16), 102.5, dq, data)
    reject("PRODUCT_DIFFERS DATACUBE_FINAL.fits")
    evidence["products"][chain.CUBE] = entry(window_cube)
    diff = evaluate()
    assert diff["status"] == "PAIRED_OUTPUTS_DIFFER" and not diff["comparison"]["dqExactWhenPresent"]
    assert diff["comparison"]["dataStatAndSupportExactlyEqual"]
    checks["isolatedDqChangeDetected"] = True
    dq[8,1,1] = 0
    data[8,1,1] += 7
    cube(window_cube, slice(5,16), 102.5, dq, data)
    evidence["products"][chain.CUBE] = entry(window_cube)
    diff = evaluate()
    assert diff["status"] == "PAIRED_OUTPUTS_DIFFER"
    assert diff["comparison"]["individualPlaneMeasures"]["DATA"][0]["maxAbsoluteDifference"] == 7
    checks["isolatedDataChangeDetected"] = True
    return {"checks": checks, "synthetic": True, "recipeExecuted": False, "scientificClosure": False}


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir=Path.cwd()) as temp:
        result = exercise(Path(temp), *map(Path,sys.argv[1:]))
    print(json.dumps(result, indent=2))
