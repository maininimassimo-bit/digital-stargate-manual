"""Compare exact Gaia XP rows to NGSL STIS spectra with no flux renormalization."""
import argparse
from hashlib import sha256
from importlib.metadata import version
import io
import json
from pathlib import Path
import sys
import zipfile

PLAN_SHA = "9e67534ff809ce72bc7b48d4358ccf5d7c4d7190b0a7a786bd9f52ff5465c9fd"


def read(path, expected=None):
    raw = path.read_bytes()
    if expected is not None and sha256(raw).hexdigest() != expected:
        raise ValueError(f"Digest differs: {path.name}")
    return raw


def offline(event, _):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.gethostbyname"}:
        raise RuntimeError("Unexpected network attempt")


def weights(np, wave, low, high):
    if not wave[0] <= low < high <= wave[-1]:
        raise ValueError("Spectrum does not cover bin")
    grid = np.r_[low, wave[(wave > low) & (wave < high)], high]
    idx = np.clip(np.searchsorted(wave, grid, side="right") - 1, 0, len(wave) - 2)
    fraction = (grid - wave[idx]) / (wave[idx + 1] - wave[idx])
    step = np.diff(grid)
    trap = np.r_[step[0], step[:-1] + step[1:], step[-1]] / 2
    total = np.bincount(idx, trap * (1 - fraction), minlength=len(wave))
    total += np.bincount(idx + 1, trap * fraction, minlength=len(wave))
    np.testing.assert_allclose(total.sum(), high - low, rtol=1e-14)
    return total


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, required=True)
    parser.add_argument("--ngsl", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    plan = json.loads(read(root / "protocollo-confronto-ngsl.json", PLAN_SHA))
    index = json.loads(read(root / "indice-partizioni.json", plan["gaiaIndexSha256"]))
    selection = json.loads(read(args.ngsl / "riscontro.json", plan["selectionSha256"]))
    hst_by_id = {r["gaiaEdr3SourceId"]: r for r in selection["selected"]}
    acquisition = (root / "archivi-cdn-verificati.json").read_bytes()
    ingress_bytes = (root / "riscontro-coefficienti.json").read_bytes()
    ingress = json.loads(ingress_bytes)
    expected = {(r["sourceId"], r["target"]) for r in index["targets"]}
    if (len(ingress["targets"]) != 9 or ingress["archiveReceiptSha256"] != sha256(acquisition).hexdigest()
            or {(r["sourceId"], r["target"]) for r in ingress["targets"]} != expected):
        raise ValueError("Ingress cohort differs")

    sys.path.insert(0, str(args.site.resolve()))
    sys.addaudithook(offline)
    import gaiaxpy
    import numpy as np
    from astropy.io import fits

    Path(gaiaxpy.__file__).resolve().relative_to(args.site.resolve())
    if version("gaiaxpy") != plan["gaiaxpy"]:
        raise ValueError("Unexpected GaiaXPy version")
    archive = io.BytesIO(read(args.ngsl / "ngsl-v2.zip", plan["hstArchiveSha256"]))

    results = []
    with zipfile.ZipFile(archive) as hst:
        for record in ingress["targets"]:
            source = record["sourceId"]
            leaf = f"{source}-continuous-row.csv"
            ref = hst_by_id[source]
            if record["csv"] != leaf or record["target"] != ref["target"]:
                raise ValueError("Source mapping differs")
            csv_path = root / leaf
            read(csv_path, record["csvSha256"])
            frame, wave = gaiaxpy.calibrate(csv_path, release=plan["release"], with_correlation=True,
                                             save_file=False, disable_info=True)
            if frame.shape != (1, 4) or wave.shape != (343,) or str(int(frame.iloc[0]["source_id"])) != source:
                raise ValueError("Unexpected calibrated source or shape")
            row = frame.iloc[0]
            flux, err = (np.asarray(row[key], dtype=float) * plan["gaiaToFlamFactor"]
                         for key in ("flux", "flux_error"))
            packed = np.asarray(row["correlation"], dtype=float)
            ii, jj = np.tril_indices(len(wave), k=-1)
            if (packed.shape != ii.shape or not np.isfinite(packed).all() or np.any(np.abs(packed) > 1 + 1e-12)
                    or not np.isfinite(flux).all() or not np.isfinite(err).all() or np.any(err <= 0)):
                raise ValueError("Invalid propagated Gaia covariance")
            corr = np.eye(len(wave))
            corr[ii, jj] = corr[jj, ii] = packed
            covariance = corr * np.outer(err, err)

            hst_bytes = hst.read(ref["member"])
            if sha256(hst_bytes).hexdigest() != ref["hstSha256"]:
                raise ValueError("NGSL member digest differs")
            with fits.open(io.BytesIO(hst_bytes), memmap=False) as image:
                columns = image[1].columns
                if (image[0].header["DATAQUAL"].lower() != "good" or columns["WAVELENGTH"].unit.lower() != "angstroms"
                        or any(columns[k].unit.lower() != "flam" for k in ("FLUX", "STATERR"))):
                    raise ValueError("Unexpected NGSL quality or units")
                h_wave = np.asarray(image[1].data["WAVELENGTH"], dtype=float) / 10
                h_flux = np.asarray(image[1].data["FLUX"], dtype=float)
                h_err = np.asarray(image[1].data["STATERR"], dtype=float)
            if not (np.all(np.diff(wave) > 0) and np.all(np.diff(h_wave) > 0)):
                raise ValueError("Nonmonotonic grid")

            bins = []
            for lo, hi in plan["binsNm"]:
                w = weights(np, wave, lo, hi)
                h = weights(np, h_wave, lo, hi)
                used = h > 0
                g, r = float(w @ flux), float(h[used] @ h_flux[used])
                full = float(w @ covariance @ w)
                diagonal = float((w * err) @ (w * err))
                if min(g, r, full, diagonal) <= 0 or not np.isfinite([g, r, full, diagonal]).all():
                    raise ValueError("Nonpositive flux or variance")
                h_frac = None
                if np.all(np.isfinite(h_err[used]) & (h_err[used] > 0)):
                    h_frac = float(np.linalg.norm(h[used] * h_err[used]) / r)
                bins.append({"bandNm": [lo, hi], "gaiaRelativeToNgsl": (g-r)/r,
                             "gaiaFormalFullSigmaFraction": float(np.sqrt(full)/g),
                             "gaiaFormalFullOverDiagonalSigma": float(np.sqrt(full/diagonal)),
                             "ngslStaterrDiagonalSigmaFraction": h_frac})
            results.append({"target": ref["target"], "sourceId": source, "bins": bins})

    bands = []
    for i, band in enumerate(plan["binsNm"]):
        absolute = [abs(r["bins"][i]["gaiaRelativeToNgsl"]) for r in results]
        bands.append({"bandNm": band, "medianAbsRelativeDifference": float(np.median(absolute)),
                      "maxAbsRelativeDifference": max(absolute)})
    output = {"schema": plan["schema"], "protocolSha256": PLAN_SHA, "ingressSha256": sha256(ingress_bytes).hexdigest(),
              "gaiaxpy": version("gaiaxpy"), "calibrationHoldoutEstablished": False,
              "nativeCalls": 0, "scientificClosures": 0, "bands": bands, "targets": results}
    data = (json.dumps(output, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    path = root / "riscontro-confronto-ngsl.json"
    if not path.exists():
        temp = path.with_suffix(".json.tmp")
        with temp.open("xb") as stream:
            stream.write(data)
        temp.rename(path)
    if path.read_bytes() != data:
        raise ValueError("Nonreproducible result")
    print(json.dumps({"sha256": sha256(data).hexdigest(), "bands": bands, "targets": len(results)}))


if __name__ == "__main__":
    main()
