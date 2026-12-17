"""Exercise the offline candidate and the unchanged MARS format verifier."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import json
import runpy
import subprocess
import sys
import tempfile

runtime, verifier, input_dir, candidate = sys.argv[1:]
sys.path.insert(0, runtime)
from astropy.io import fits

functions = runpy.run_path(candidate)
seal = functions["add_missing_checksums"]
image_header = functions["image_header"]
digest = functions["digest"]
pin = "0472464fe66211c5b4285fe34223979010b88660c6c77fd0f0925fcd8e123391"
original = Path(input_dir) / "testimone.fits"
raw = original.read_bytes()
assert digest(raw) == pin
assert digest(Path(verifier).read_bytes()) == (
    "d20f9314fc6017db72e900b42647ff7a87fd7f5ee354ed253206c3909d92b719"
)


def replace_header(payload, header, offset):
    return header.tostring(endcard=True, padding=True).encode("ascii") + payload[offset:]


def reject(expected, payload, expected_pin):
    try:
        seal(payload, expected_pin)
    except ValueError as exc:
        assert str(exc) == expected, str(exc)
    else:
        raise AssertionError(f"Unexpected acceptance for {expected}")
    return expected


def readback(product, folder, name, error=None):
    target = folder / name
    with target.open("xb") as file:
        file.write(product)
    proc = subprocess.run(
        [sys.executable, "-I", "-B", "-S", verifier, runtime, "readback", input_dir,
         str(target), digest(product), pin],
        capture_output=True, text=True, timeout=40,
    )
    if error:
        assert proc.returncode != 0 and proc.stderr.splitlines()[-1].endswith(error), proc.stderr
        return error
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)["result"]


header, start = image_header(raw)
del header["CHECKSUM"]
raw_missing_one = replace_header(raw, header, start)
del header["DATASUM"]
unsigned = replace_header(raw, header, start)
sealed = seal(unsigned, digest(unsigned))
sealed_again = seal(unsigned, digest(unsigned))
assert sealed == sealed_again and sealed != unsigned
sealed_header, sealed_start = image_header(sealed)
assert raw[start:] == sealed[sealed_start:]
with fits.open(BytesIO(sealed), memmap=False) as stack:
    assert stack[0].verify_checksum() == stack[0].verify_datasum() == 1

failures = {
    "wrongInputDigest": reject("MARS_CHECKSUM_INPUT_PIN", unsigned, pin),
    "originalWithChecksums": reject("MARS_CHECKSUM_PREEXISTING_CARD", raw, pin),
    "singleExistingCard": reject("MARS_CHECKSUM_PREEXISTING_CARD", raw_missing_one, digest(raw_missing_one)),
}
with tempfile.TemporaryDirectory(prefix="dsg-mars-seal-") as directory:
    scratch = Path(directory)
    positive = readback(sealed, scratch, "checked.fits")
    failures["unsealedProduct"] = readback(unsigned, scratch, "unsigned.fits", "MARS_FORMAT_CHECKSUM_MISSING")
    altered_header = header.copy()
    altered_header["CRPIX1"] += 0.001
    alternate = replace_header(raw, altered_header, start)
    altered_sealed = seal(alternate, digest(alternate))
    failures["wcsAlterationEvenWhenSealed"] = readback(
        altered_sealed, scratch, "wrong-sky.fits", "MARS_FORMAT_WCS_DRIFT"
    )

assert original.read_bytes() == raw
print(json.dumps({
    "schema": "BKL046_MARS_FITS_CHECKSUM_CANDIDATE_OFFLINE_V1",
    "originalSha256": pin,
    "inputWithoutChecksumsSha256": digest(unsigned),
    "outputSha256": digest(sealed),
    "dataBlocksSha256": sha256(raw[start:]).hexdigest(),
    "originalUnchanged": True,
    "dataBlocksByteIdentical": True,
    "repeatByteIdentical": True,
    "independentReadback": positive,
    "rejections": failures,
    "nativeAdmissionRequested": False,
    "installed": False,
    "scientificClosures": 0,
}, indent=2))

