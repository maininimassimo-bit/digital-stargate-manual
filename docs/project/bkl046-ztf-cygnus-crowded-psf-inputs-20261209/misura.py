"""Verify Cygnus pair support using the exact M20 selector and stamp prechecks."""
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import sys


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def instrument(source):
    start = source.index('        try:\n            weights = q["shifted_weights"]')
    end = source.index("    pixels = image[", start)
    end_preflight = source.index("    cols = np.stack", end)
    return source[:start] + "        support[patch] = True\n" + source[end:end_preflight] + '    return dict(status="SUPPORT_OK")\n'


def main(archive, reference, runtime, output, recovery=None):
    root = Path(__file__).parent
    authority = "3c58a97c7a4d9069627ad6ce4b79e08fc205c053f26c65bf73d2ac0d9c64c4d0"
    plan = json.loads(pinned(root / "protocollo.json", authority))
    acquisition = json.loads(pinned(root / "acquisizione.json",
                                    "e0e23056cb6d602f33e002c1fab7716a49ce7ca04044705dafb22aa35a47398e"))
    manifest = json.loads(pinned(archive / "acquisizione.json", plan["manifestSha256"]))
    source = reference / "verifica.py"
    raw = pinned(source, "a4410e8e8ae9a3e9ed4aa8934e49930dad9ea1f6adb655cb842b1fa600714066").decode()
    policy = json.loads(pinned(reference / "protocollo.json",
                               "1c79fdd0c61c3b69ecf8dd8f5e115b27aad95745b06bef7cbaa63de85967d11b"))
    catalog = acquisition["catalog"]
    if acquisition["protocolSha256"] != authority or catalog["countResponse"]["data"] != [[catalog["rows"]]]:
        raise ValueError("Catalog acquisition certainty differs")
    policy.update(catalogSha256=catalog["sha256"], centerDegrees=plan["center"],
                  selectionRadiusArcsec=plan["candidateRadiusArcsec"])
    sys.path.insert(0, str(runtime))
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import WCS

    libs = {"__file__": str(source), "__name__": "cygnus_pair_reference"}
    exec(compile(raw, str(source), "exec"), libs)
    probe = dict(np=np)
    exec(compile(instrument(raw), str(source), "exec"), probe)
    pairs = libs["catalog_pairs"](np, root / catalog["leaf"], policy)
    roster = {(row["referenceId"], row["role"]): row for row in manifest["inputs"]}
    products = {(row["ref"], row["product"]): row for row in acquisition["products"]}
    for record in products.values():
        if record["acquired"] and len(pinned(root / record["leaf"], record["sha256"])) != record["bytes"]:
            raise ValueError("Auxiliary product size changed")

    verified = list(acquisition["verifiedInputVisits"])
    recovery_sha = None
    if recovery is not None:
        recovery_sha = "8480955a3e39395d1da92b624f65fa9177ac309f4aba5fa7c85eb20dd3e00707"
        recovered = json.loads(pinned(recovery, recovery_sha))
        for row in (item for item in recovered if "leaf" in item):
            ref, role = row["ref"], row["product"]
            if products[ref, role]["acquired"] or role != "sciimlog.txt":
                raise ValueError("Unexpected recovered product")
            log = pinned(root / row["leaf"], row["sha256"])
            identity, = re.findall(rb"^inpquadimg = .*?(/ztf_[0-9]+_000768_zr_c02_o_q4\.fits)$", log, re.M)
            if identity != f"/ztf_{ref}_000768_zr_c02_o_q4.fits".encode() or len(log) != row["bytes"]:
                raise ValueError("Recovered log identity differs")
            (fwhm, noise), = re.findall(rb"mag-limit from semi-empirical formula = [-\d.]+ mag "
                                         rb"\(inputs: zp=0 mag, fwhm=([\d.]+) pix, snrlim=5, sigmapix=([\d.]+) DN", log)
            zp, = re.findall(rb"absolute photometric calibration zero point = ([\d.]+) mag", log)
            psf = products[ref, "sciimgdaopsfcent.fits"]
            if not psf["acquired"] or abs(float(fwhm) - psf["fwhmPix"]) > 1e-7 or not float(noise) > 0:
                raise ValueError("Recovered log and PSF calibration differ")
            products[ref, role] = dict(row, zpMag=float(zp), sigmaPixDn=float(noise))
            verified.append(ref)
        verified.sort()

    def get_fits(visit, role):
        row = roster[visit, role]
        raw = pinned(archive / "ritagli" / row["path"], row["sha256"])
        with fits.open(BytesIO(raw), memmap=False) as image:
            plane = image[0]
            if plane.header["FIELDID"] != 768 or plane.data.shape != tuple(reversed(row["header"]["shape"])):
                raise ValueError("Cygnus FITS identity changed")
            return plane.data.copy(), plane.header.copy(), WCS(plane.header).celestial

    q = dict(np=np, extent=4, axis=np.arange(-4, 5))
    # Keep the original subpixel template convention for verified-visit fits.
    subscript = 'def shifted_weights'
    helper = pinned(Path("O:/BKL046-ZTF-Orion-Poisson-GLS-20261207/fonti/orion.py"),
                    "c687688c8bbf398da34451119b29a8a247d67018a9d2630042bf8025497e164f").decode()
    start = helper.index(subscript)
    end = helper.index("\ndef validate_kernel", start)
    helper_scope = dict(np=np, axis=q["axis"])
    exec(compile(helper[start:end], "<archived PSF shift>", "exec"), helper_scope)
    q["shifted_weights"] = helper_scope["shifted_weights"]

    supports = {p["faint"]: {} for p in pairs}
    limited_fits = []
    statuses = Counter()
    for ref in plan["visits"]:
        science, header, iw = get_fits(ref, "science")
        mask, _, mw = get_fits(ref, "mask")
        complete = ref in verified
        if complete:
            psf = products[ref, "sciimgdaopsfcent.fits"]
            log = products[ref, "sciimlog.txt"]
            if abs(float(header["MAGZP"]) - log["zpMag"]) > 1e-5:
                raise ValueError("Log zero point differs from science FITS")
            with fits.open(BytesIO(pinned(root / psf["leaf"], psf["sha256"])), memmap=False) as hdus:
                empirical = np.maximum(hdus[0].data.astype(float), 0)
                empirical /= empirical.sum()
        for pair in pairs:
            status = probe["measure"](q, pair, science, mask, iw, mw, header, None, None)["status"]
            statuses[status] += 1
            supports[pair["faint"]][ref] = status
            if complete and status == "SUPPORT_OK":
                fit = libs["measure"](q, pair, science, mask, iw, mw, header, log, empirical)
                limited_fits.append(dict(faint=pair["faint"], visit=ref, status=fit["status"], fit=fit))

    eligible = [pair for pair in pairs if all(value == "SUPPORT_OK" for value in supports[pair["faint"]].values())]
    by_separation = []
    for k, (low, high) in enumerate(((2, 3), (3, 4.5), (4.5, 6))):
        def in_range(p):
            x = p["separation"]
            return low <= x < high or k == 2 and x == high
        by_separation.append(dict(separationArcsec=[low, high], candidates=sum(map(in_range, pairs)),
                                  supportAllFour=sum(map(in_range, eligible))))
    result = dict(schema="BKL046_ZTF_CYGNUS_CROWDED_SUPPORT_V1", catalogRows=catalog["rows"],
                  candidatePairs=len(pairs), supportAllFour=len(eligible), bySeparation=by_separation,
                  stampPrechecks=dict(statuses), verifiedInputVisits=verified,
                  limitedNominalFits=limited_fits, pairs=pairs, support=supports,
                  fullTransferSupport=False, nativeExecutions=0, scientificClosures=0)
    if recovery_sha is not None:
        result["recoverySha256"] = recovery_sha
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(result, writer, sort_keys=True, indent=2, allow_nan=False)
        writer.write("\n")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
