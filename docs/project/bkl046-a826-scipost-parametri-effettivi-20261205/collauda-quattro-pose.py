"""Exercise the four-pose checker with synthetic FITS and original delivery sidecars."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from astropy.io import fits


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("deliveries", type=Path)
    parser.add_argument("historical_contract", type=Path)
    args = parser.parse_args()
    verifier = Path(__file__).with_name("verifica-quattro-pose.py")
    expected = json.loads(args.historical_contract.read_bytes())["historicalParameters"]
    with tempfile.TemporaryDirectory(prefix="effective-a826-fixture-") as tmp:
        lab = Path(tmp)
        receipts = []
        for tag in ("01", "02", "03", "04"):
            package = lab / f"pacchetto-posa-{tag}"
            package.mkdir()
            sidecar = shutil.copyfile(args.deliveries / package.name / "consegna.json", package / "consegna.json")
            delivery = json.loads(sidecar.read_bytes())
            archive = lab / f"risultato-posa{tag}"
            archive.mkdir()
            hdu = fits.PrimaryHDU()
            hdu.header["HIERARCH ESO PRO REC1 ID"] = "muse_scipost"
            hdu.header["HIERARCH ESO PRO REC1 PIPE ID"] = "muse/2.8.7"
            for index, (name, value) in enumerate(expected.items(), 1):
                hdu.header[f"HIERARCH ESO PRO REC1 PARAM{index} NAME"] = name
                hdu.header[f"HIERARCH ESO PRO REC1 PARAM{index} VALUE"] = str(value)
            product = archive / "DATACUBE_FINAL.fits"
            hdu.writeto(product)
            raw = product.read_bytes()
            receipt = archive / "riscontro-scipost.json"
            receipt.write_text(json.dumps({
                "stage": delivery["stage"],
                "inputTransferSha256": delivery["transfer"]["sha256"],
                "archiveContentVerified": True,
                "verifiedInputIfus": 24,
                "products": {product.name: {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}},
            }), encoding="utf-8")
            receipts.append(receipt)

        def run(case, error=None):
            output = lab / f"{case}.json"
            process = subprocess.run(
                [sys.executable, "-B", str(verifier), str(lab), str(args.historical_contract), str(output)],
                capture_output=True, timeout=35, text=True,
            )
            if error is not None:
                if process.returncode == 0 or error not in process.stderr or output.exists():
                    raise RuntimeError(f"{case}: invalid evidence accepted\n{process.stderr}")
                return None
            if process.returncode:
                raise RuntimeError(process.stderr)
            return output.read_bytes()

        first = run("replica-a")
        result = json.loads(first)
        if (first != run("replica-b") or result["verifiedExposures"] != 4
                or not result["allHistoricalParametersMatched"]
                or [x["matchedHistoricalParameters"] for x in result["exposures"].values()] != [25] * 4):
            raise RuntimeError("The four synthetic exposures did not match exactly")
        correct = receipts[1].read_bytes()
        receipts[1].write_bytes(receipts[0].read_bytes())
        run("swapped", "archive does not bind to the frozen exposure")
        receipts[1].unlink()
        run("missing", "FileNotFoundError")
        receipts[1].write_bytes(correct)
        with receipts[2].with_name("DATACUBE_FINAL.fits").open("ab") as product:
            product.write(b"X")
        run("mutated", "Archived product hash differs")
    print(json.dumps({
        "exposures": 4,
        "parametersPerExposure": 25,
        "identicalRuns": True,
        "negativeCasesRejected": ["swappedReceipt", "missingReceipt", "mutatedFits"],
        "scientificClosuresAdded": 0,
    }))


if __name__ == "__main__":
    main()
