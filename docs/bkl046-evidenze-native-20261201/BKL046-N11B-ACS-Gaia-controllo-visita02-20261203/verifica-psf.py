import csv
import io
import json
from hashlib import sha256
from pathlib import Path
import sys


def main():
    directory, runtime, support, archive = map(Path, sys.argv[1:])
    previous = archive / "BKL046-N11B-ACS-allineamento-visite-20261203"
    loader = previous / "verifica.py"
    source = loader.read_bytes()
    if sha256(source).hexdigest() != "2d510ad05aaa905f7d8514fcba611fbd9292cc2b8953b082870a31b20684c4ea":
        raise ValueError("Frozen loader changed")
    raw = (previous / "riscontro.json").read_bytes()
    if sha256(raw).hexdigest() != "aec162df9f89bf64df9e9dcc913a999721a7d48d022a98c950a5ce0932f73890":
        raise ValueError("Frozen alignment changed")
    shift = json.loads(raw)["shiftReferencePixels"]
    prefix, _ = source.decode().split("    def highpass(image,mask):", 1)
    ns = {"__file__": str(loader)}
    args = sys.argv
    try:
        sys.argv = [str(loader), str(directory), str(runtime), str(support), str(archive)]
        exec(compile(prefix + "    return locals()\n", str(loader), "exec"), ns)
        inputs = ns["main"]()
    finally:
        sys.argv = args

    np = inputs["np"]
    from astropy import units as u
    from astropy.coordinates import SkyCoord
    from astropy.io.fits import getheader
    from astropy.time import Time
    from scipy.optimize import least_squares

    reference = inputs["reference"]
    images = inputs["source_images"]
    earlier = archive / "BKL046-N11B-HST-copertura-continuo-20261203"
    spans = {
        ("01","F550M"):(52969.88433485,52969.91743735),
        ("01","F658N"):(52969.95080485,52969.96180068),
        ("01","F660N"):(52969.97664966,52969.98764550),
        ("01","F814W"):(52969.85765670,52969.86466987),
        ("02","F550M"):(52635.35861057,52635.37775492),
        ("02","F658N"):(52635.41539316,52635.42638899),
        ("02","F660N"):(52635.42841390,52635.43940973),
        ("02","F814W"):(52635.34538131,52635.35239603),
    }
    epochs = {}
    for (visit,band),span in spans.items():
        name = f"hst_9419_{visit}_acs_wfc_{band.lower()}.fits"
        header = getheader(earlier/name,0)
        if (header["EXPSTART"],header["EXPEND"]) != span:
            raise ValueError(f"Original exposure epoch differs: {name}")
        epochs[visit,band] = Time(sum(span)/2,format="mjd",scale="utc").jyear

    astrometry_raw=(archive/"BKL046-N11B-ACS-Gaia-astrometria-assoluta-20261203"/"riscontro.json").read_bytes()
    second_raw=(directory/"riscontro.json").read_bytes()
    if sha256(second_raw).hexdigest() != "284894f8f29a15eee1d5311f16f0bd23dd04e73f7c09c73a5ff9a54ff09c0910":
        raise ValueError("Frozen visit 02 astrometric validation differs")
    second=json.loads(second_raw)
    if not second["observed"]["predeclaredGatePassed"] or any(
            row["predeclaredGatePassed"] for row in second["rotatedControls"]):
        raise ValueError("Visit 02 astrometric control refused")
    accepted_second={source_id:fold["shiftPixels"] for fold in second["observed"]["folds"]
                     for source_id in fold["heldOutMatchedIds"]}
    if sha256(astrometry_raw).hexdigest() != "198b56218149eab347f4e6650ff1e93e3e604a7c25754d590a3dd0a826f43368":
        raise ValueError("Frozen astrometric validation differs")
    astrometry=json.loads(astrometry_raw)
    if not astrometry["observed"]["predeclaredGatePassed"] or any(
            row["predeclaredGatePassed"] for row in astrometry["rotatedControls"]):
        raise ValueError("Astrometric control refused")
    accepted_shifts={source_id:fold["shiftPixels"] for fold in astrometry["observed"]["folds"]
                     for source_id in fold["heldOutMatchedIds"]}
    if len(accepted_shifts)!=8:
        raise ValueError("Expected eight held-out associations")
    catalog = (archive/"BKL046-N11B-ACS-PSF-Gaia-20261203"/"gaia-dr3.csv").read_bytes()
    catalog_pin = "b72dd0ec53e6ca2276bd60eab696a01dbc07e89194f91cc39b0e3aae366582ad"
    if sha256(catalog).hexdigest() != catalog_pin:
        raise ValueError("Frozen Gaia cutout differs")
    rows = list(csv.DictReader(io.StringIO(catalog.decode("utf-8-sig"))))
    cielo = SkyCoord([float(row["ra"]) for row in rows]*u.deg,
                     [float(row["dec"]) for row in rows]*u.deg)
    distances = cielo[:,None].separation(cielo[None,:]).arcsec
    np.fill_diagonal(distances,np.inf)
    nearest = np.min(distances,axis=1)
    reference_bound = 18,398
    grid_y, grid_x = np.mgrid[-5:6, -5:6]
    fits_grid = grid_x**2 + grid_y**2 <= 25
    xx, yy = grid_x[fits_grid], grid_y[fits_grid]

    def measure(wcs, image, mask, sky):
        px, py = map(float, wcs.world_to_pixel(sky))
        x, y = round(px), round(py)
        if not (5 <= x < image.shape[1] - 5 and 5 <= y < image.shape[0] - 5):
            return None
        values = image[y + yy, x + xx]
        if not (np.isfinite(values).all() and mask[y + yy, x + xx].all()):
            return None
        sky_values = values[xx**2 + yy**2 >= 16]
        bg = float(np.median(sky_values))
        scale = max(float(values.max() - bg), 1e-12)
        signal = (values - bg) / scale

        def residual(p):
            level, slope_x, slope_y, amp, cx, cy, log_x, log_y, z = p
            sx, sy, rho = np.exp(log_x), np.exp(log_y), np.tanh(z)
            u, v = (xx - cx) / sx, (yy - cy) / sy
            peak = np.exp(-0.5 * (u*u - 2*rho*u*v + v*v) / (1 - rho*rho))
            return level + slope_x*xx + slope_y*yy + amp*peak - signal

        fit = least_squares(
            residual, [0, 0, 0, 1, px - x, py - y, 0, 0, 0],
            bounds=([-1, -.5, -.5, .15, -2.5, -2.5, -.8, -.8, -1.1],
                    [1, .5, .5, 5, 2.5, 2.5, 1.15, 1.15, 1.1]),
            max_nfev=160, loss="soft_l1", f_scale=.04,
        )
        _, _, _, amp, cx, cy, log_x, log_y, z = fit.x
        noise = float(np.sqrt(np.mean(fit.fun**2)))
        sx, sy, rho = np.exp(log_x), np.exp(log_y), np.tanh(z)
        covariance = np.array([[sx*sx, rho*sx*sy], [rho*sx*sy, sy*sy]])
        minor, major = 2.354820045 * .05 * np.sqrt(np.linalg.eigvalsh(covariance))
        if (not fit.success or np.any(fit.active_mask) or
                np.hypot(x + cx - px, y + cy - py) > 1.7 or
                noise > .09 or amp < 12*noise or minor < .045 or major > .24 or major/minor > 2.2):
            return None
        return [float(minor), float(major), float(np.sqrt(minor*major)), noise]

    records = []
    skipped_bounds = 0
    for i,(row,position) in enumerate(zip(rows,cielo,strict=True)):
        x,y = map(float,reference.world_to_pixel(position))
        if not (reference_bound[0]<=x<reference_bound[1] and reference_bound[0]<=y<reference_bound[1]):
            skipped_bounds += 1
            continue
        if row["source_id"] not in accepted_shifts or row["source_id"] not in accepted_second:
            continue
        abs_dx,abs_dy=accepted_shifts[row["source_id"]]
        proper_motion_available = bool(row["pmra"] and row["pmdec"])
        good_astrometry = bool(proper_motion_available and row["ruwe"] and float(row["ruwe"]) <= 1.4 and
                               float(row["ra_error"]) <= 2 and float(row["dec_error"]) <= 2 and
                               row["duplicated_source"].lower()=="false" and nearest[i] >= .30)
        modes = {"firstAbsolutePlusEarlierRelative":{}, "independentAbsolutePerVisit":{}}
        for (visit,band),(wcs,image,mask,_) in images.items():
            dt = epochs[visit,band] - float(row["ref_epoch"])
            epoch_position = position
            if proper_motion_available:
                epoch_position = position.spherical_offsets_by(
                    float(row["pmra"])*dt*u.mas,float(row["pmdec"])*dt*u.mas)
            ref_x,ref_y=reference.world_to_pixel(epoch_position)
            label=f"{visit}-{band}"
            offset_a = np.asarray([abs_dx,abs_dy]) + (shift if visit=="02" else [0,0])
            offset_b = accepted_second[row["source_id"]] if visit=="02" else [abs_dx,abs_dy]
            for mode,offset in (("firstAbsolutePlusEarlierRelative",offset_a),("independentAbsolutePerVisit",offset_b)):
                shifted=reference.pixel_to_world(ref_x+offset[0],ref_y+offset[1])
                modes[mode][label]=measure(wcs,image,mask,shifted)
        records.append(dict(sourceId=row["source_id"],gMagnitude=float(row["phot_g_mean_mag"]) if row["phot_g_mean_mag"] else None,
                            nearestGaiaArcsec=float(nearest[i]),properMotionAvailable=proper_motion_available,
                            tighterGaiaScreen=good_astrometry,measures=modes))

    summaries = []
    for mode in ("firstAbsolutePlusEarlierRelative","independentAbsolutePerVisit"):
        for strict in (False,True):
            subset = [r for r in records if r["tighterGaiaScreen"] or not strict]
            complete = [r["sourceId"] for r in subset if all(r["measures"][mode].values())]
            pairs = {}
            for band in ("F550M","F658N","F660N","F814W"):
                a,b=f"01-{band}",f"02-{band}"
                differences = [r["measures"][mode][b][2]-r["measures"][mode][a][2] for r in subset
                               if r["measures"][mode][a] is not None and r["measures"][mode][b] is not None]
                pairs[band] = dict(count=len(differences),medianWidthDeltaArcsec=
                                   float(np.median(differences)) if differences else None)
            summaries.append(dict(mode=mode,tighterGaiaScreen=strict,candidates=len(subset),allBands=complete,pairs=pairs))
    result=dict(schema="BKL046_N11B_ACS_PSF_GAIA_INDEPENDENT_BY_VISIT_V1",gaiaCatalogSha256=catalog_pin,
                inputCatalogRows=len(rows),outOfReference=skipped_bounds,retained=len(records),
                hstEpochMjd={f"{v}-{b}":sum(s)/2 for (v,b),s in spans.items()},
                linearProperMotionAppliedWhenAvailable=True,relativeShiftReferencePixels=shift,summary=summaries,
                records=records,allSourcesHeldOutInRegistration=True,empiricalPsfQualified=False,nativeExecutions=0)
    with (directory / "riscontro-psf.json").open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")
    print(json.dumps({key: value for key, value in result.items() if key != "records"}))


if __name__ == "__main__":
    main()
