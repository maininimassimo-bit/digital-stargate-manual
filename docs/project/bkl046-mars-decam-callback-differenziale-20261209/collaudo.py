"""Exercise the candidate callback with the actual FITS triplet and synthetic XISF."""

from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

from verifica_prodotto import ARMS, DECODER_SHA, bind_product_verifier


def reject(run, reason):
    try:
        run()
    except ValueError as exc:
        if str(exc) != reason:
            raise
    else:
        raise AssertionError(f"Expected {reason}")


def main(output, packages, archive, custody_case):
    sys.path.insert(0, str(packages.resolve(strict=True)))
    decoder = custody_case / "verifica_xisf.py"
    if sha256(decoder.read_bytes()).hexdigest() != DECODER_SHA:
        raise ValueError("Unexpected decoder")
    source = runpy.run_path(str(decoder))
    encode = runpy.run_path(str(custody_case / "collaudo.py"))["encode"]
    expected_scope = {"operation": "fixture-operation", "reservation": "fixture-reservation",
                      "session": 2, "request": "fixture-request"}
    invocations = {arm: f"fixture-{arm}" for arm in ARMS}
    checks_until_revocation = None

    def live(binding):
        nonlocal checks_until_revocation
        assert binding == expected_scope
        if checks_until_revocation is None:
            return True
        checks_until_revocation -= 1
        return checks_until_revocation >= 0

    verify = bind_product_verifier(archive, decoder, session_scope=expected_scope,
                                   invocations=invocations, assert_live=live)
    manifest = json.loads((archive / "manifest.json").read_bytes())
    proofs = {}
    for arm in ARMS:
        row = manifest["original"] if arm == "original" else manifest["variants"][arm]
        header, plane = source["source"]("Orion", (archive / row["name"]).read_bytes(), arm=arm)
        data = encode(source["NS"], header, plane)
        slot = dict(expected_scope, field="Orion", arm=arm, invocation=invocations[arm])
        proof = verify(slot, data)
        assert proof["arm"] == arm and proof["inputFitsSha256"] == row["sha256"]
        proofs[arm] = proof["samplesCompared"]
        if arm != "original":
            crossed = dict(slot, arm="original", invocation=invocations["original"])
            reject(lambda: verify(crossed, data), "XISF_PIXELS_CHANGED")
    identity_errors = (dict(slot, request="other"), dict(slot, reservation="other"),
                       dict(slot, session=True), dict(slot, invocation="other"),
                       dict(slot, arm="original"), dict(slot, field="M20"))
    for spoiled in identity_errors:
        reject(lambda: verify(spoiled, data), "DECAM_SPFC_DIFFERENTIAL_PRODUCT_SCOPE")
    checks_until_revocation = 1
    reject(lambda: verify(slot, data), "DECAM_SPFC_DIFFERENTIAL_ADMISSION")
    report = {"cases": proofs, "crossedProductRefusals": 2, "invalidScopesRefused": len(identity_errors),
              "admissionLostDuringVerificationRefused": True, "nativeExecutions": 0, "scientificClosure": False}
    with output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
