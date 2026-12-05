"""Evaluate held-out Gaia agreement for two F606W exposures of 47 Tuc."""
from collections import Counter
import csv
from io import StringIO
from hashlib import sha256
import json
from pathlib import Path
import sys
import warnings


def checked(path, expected):
    data = path.read_bytes()
    assert sha256(data).hexdigest() == expected, path
    return json.loads(data)


def measurement(np, sci, err, dq, x, y, plan):
    height, width = sci.shape
    step = plan["peakSearchPx"]
    cx, cy = int(round(x)), int(round(y))
    if not (step + 5 <= cx < width - step - 5 and step + 5 <= cy < height - step - 5):
        return "EDGE", None
    ys, xs = np.mgrid[cy-step:cy+step+1, cx-step:cx+step+1]
    values = sci[ys, xs]
    in_range = np.hypot(xs - x, ys - y) <= step
    if not np.isfinite(values[in_range]).all():
        return "NONFINITE_SEARCH", None
    j, i = np.unravel_index(np.argmax(np.where(in_range, values, -np.inf)), values.shape)
    px, py = int(xs[j, i]), int(ys[j, i])
    data = sci[py-4:py+5, px-4:px+5].astype(float)
    errors = err[py-4:py+5, px-4:px+5].astype(float)
    flags = dq[py-4:py+5, px-4:px+5]
    good = np.isfinite(data) & np.isfinite(errors) & (errors > 0) & (flags == 0)
    uv = np.arange(-4, 5)
    dist = np.maximum(abs(uv[:, None]), abs(uv[None, :]))
    if not good[dist <= 2].all():
        return "DQ_OR_ERR_CORE", None
    if data[4, 4] >= plan["maximumSaturationElectrons"]:
        return "HIGH_PEAK", None
    sky = good & (dist >= 3)
    if sky.sum() < 35:
        return "SKY_SUPPORT", None
    signal = data - np.median(data[sky])
    core = dist <= 1
    snr = signal[core].sum() / np.linalg.norm(errors[core])
    if snr < plan["minimumPatchSNR"]:
        return "LOW_SNR", None
    weights = np.maximum(signal[core], 0).reshape(3, 3)
    delta = np.arange(-1, 2)
    point = [float(px + (weights * delta[None, :]).sum() / weights.sum()),
             float(py + (weights * delta[:, None]).sum() / weights.sum())]
    return "MEASURED", dict(center=point, peak=[px, py], diagnosticSnr=float(snr))


def fits_holdout(np, rows, plan):
    training = [r for r in rows if r["role"] == "training" and r["state"] == "MEASURED"]
    testing = [r for r in rows if r["role"] == "holdout" and r["state"] == "MEASURED"]
    result = dict(training=len(training), holdout=len(testing))
    if len(training) < plan["minimumTraining"] or len(testing) < plan["minimumHoldout"]:
        return dict(result, state="INSUFFICIENT_COUNTS")
    tr_x = np.asarray([r["projection"] for r in training])
    tr_y = np.asarray([r["center"] for r in training])
    te_x = np.asarray([r["projection"] for r in testing])
    te_y = np.asarray([r["center"] for r in testing])
    span = np.ptp(tr_x, axis=0)
    offset = np.median(tr_y - tr_x, axis=0)
    origin = np.mean(tr_x, axis=0)

    def design(coords):
        return np.column_stack((np.ones(len(coords)), (coords - origin) / 1000))

    train_design = design(tr_x)
    condition = np.linalg.cond(train_design)
    result.update(trainingSpan=span.tolist(), condition=float(condition))
    if min(span) < plan["minTrainingSpanPixels"] or condition > plan["maxAffineCondition"]:
        return dict(result, state="INSUFFICIENT_GEOMETRY")
    coeffs, _, rank, _ = np.linalg.lstsq(train_design, tr_y-tr_x, rcond=None)
    assert rank == 3
    guesses = dict(raw=te_x, translation=te_x+offset, affine=te_x+design(te_x)@coeffs)
    threshold = plan["descriptiveThresholdPx"]
    metrics = {}
    for name, prediction in guesses.items():
        distances = np.linalg.norm(prediction-te_y, axis=1)
        for row, distance in zip(testing, distances, strict=True):
            row.setdefault("heldout", {})[name] = float(distance)
        metrics[name] = dict(median=float(np.median(distances)), p90=float(np.quantile(distances,.9)),
                             withinQuarterPixel=int((distances<=threshold).sum()))
    return dict(result, state="HELDOUT_EVALUATED", metrics=metrics,
                trainingIds=[r["sourceId"] for r in training], holdoutIds=[r["sourceId"] for r in testing])


def main(output, volume, deps, expected):
    sys.path.insert(0, str(deps))
    import astropy
    from astropy import units as u
    from astropy.coordinates import SkyCoord, get_body_barycentric
    from astropy.io import fits
    from astropy.time import Time
    from astropy.wcs import WCS, FITSFixedWarning
    import numpy as np

    warnings.filterwarnings("ignore", category=FITSFixedWarning)
    warnings.filterwarnings("ignore", message=".*distance overridden.*")
    assert (np.__version__, astropy.__version__) == ("2.3.5", "7.2.0")
    plan = checked(output/"protocollo.json", expected)
    query = (output/"query.adql").read_bytes()
    assert sha256(query).hexdigest() == plan["querySha256"]
    catalog_bytes = (output/"gaia-dr3.csv").read_bytes()
    assert sha256(catalog_bytes).hexdigest() == plan["catalog"]
    catalog = []
    for row in csv.DictReader(StringIO(catalog_bytes.decode("utf-8-sig"))):
        source = {"source_id": row["source_id"]}
        source.update({key: float(row[key]) if row[key] else None for key in
                       ("ra", "dec", "ref_epoch", "pmra", "pmdec", "parallax", "ruwe", "ra_error", "dec_error")})
        catalog.append(source)
    assert len({r["source_id"] for r in catalog}) == len(catalog) == plan["catalogRows"]
    rec = []
    for folder, manifest in plan["acquisitions"].items():
        rec.extend((folder, entry) for entry in checked(volume/folder/"acquisizione.json", manifest)["records"]
                   if entry["observation"] in plan["observations"])
    assert len(rec) == len(plan["observations"])
    reports = []
    for folder, entry in rec:
        obs = entry["observation"]
        item, = entry["entries"]
        path = volume/folder/"source"/item["file"]
        with path.open("rb") as stream:
            from hashlib import file_digest
            assert file_digest(stream, "sha256").hexdigest() == item["sha256"]
        with fits.open(path, memmap=False) as hdul:
            prim = hdul[0].header
            assert prim["ROOTNAME"].lower()==obs and prim["FILTER"]=="F606W" and prim["PROPOSID"]==11452 and prim["TARGNAME"]=="47TUC"
            epoch = Time((prim["EXPSTART"]+prim["EXPEND"])/2,format="mjd",scale="utc")
            earth = get_body_barycentric("earth", epoch).xyz.to_value("au")
            dt = epoch.tcb.jyear - np.asarray([r["ref_epoch"] for r in catalog])
            dec0 = np.asarray([r["dec"] for r in catalog])
            ra = np.asarray([r["ra"] for r in catalog]) + dt*np.array([r["pmra"] or 0 for r in catalog])/3.6e6/np.cos(np.deg2rad(dec0))
            dec = dec0 + dt*np.array([r["pmdec"] or 0 for r in catalog])/3.6e6
            lon, lat = np.deg2rad([ra,dec])
            vectors = np.array([np.cos(lat)*np.cos(lon),np.cos(lat)*np.sin(lon),np.sin(lat)])
            parallax = np.array([max(0.,r["parallax"] or 0.) for r in catalog])
            shifted = vectors - earth[:,None]*np.deg2rad(parallax/3.6e6)
            sky = SkyCoord(x=shifted[0]*u.one, y=shifted[1]*u.one, z=shifted[2]*u.one,
                           representation_type="cartesian",frame="icrs")
            angle = sky.spherical
            distance = shifted / np.linalg.norm(shifted, axis=0)
            declination = angle.lat.deg
            order = np.argsort(declination, kind="stable")
            sorted_lat = declination[order]
            separation = np.full(len(catalog), np.inf)
            latitude_limit = plan["isolationArcsec"] / 3600
            for idx, lat in enumerate(declination):
                first = np.searchsorted(sorted_lat, lat-latitude_limit, side="left")
                last = np.searchsorted(sorted_lat, lat+latitude_limit, side="right")
                neighbors = order[first:last]
                neighbors = neighbors[neighbors != idx]
                if len(neighbors):
                    chord = np.linalg.norm(distance[:, neighbors] - distance[:, idx, None], axis=0)
                    separation[idx] = np.rad2deg(2*np.arcsin(chord.min()/2))*3600
            for sci in (h for h in hdul if h.name=="SCI"):
                chip = int(sci.header["CCDCHIP"])
                n = sci.ver
                assert sci.header["BUNIT"]=="ELECTRONS"
                wcs = WCS(sci.header,hdul).celestial
                pixels = np.array(wcs.world_to_pixel_values(angle.lon.deg,angle.lat.deg)).T
                rows = []
                height, width = sci.shape
                for pixel, g, sep in zip(pixels,catalog,separation,strict=True):
                    x,y = pixel
                    if not (0 <= x < width and 0 <= y < height):
                        continue
                    source = str(g["source_id"])
                    split = ("training","holdout")[sha256(source.encode()).digest()[0]%2]
                    row = dict(sourceId=source, role=split, projection=pixel.tolist())
                    rows.append(row)
                    if not all(g[field] is not None for field in ("pmra","pmdec","ruwe","ra_error","dec_error")) or g["ruwe"] > plan["ruweMax"]:
                        row["state"] = "GAIA_QUALITY"
                    elif sep < plan["isolationArcsec"]:
                        row["state"] = "CATALOG_NEIGHBOR"
                    else:
                        state, value = measurement(np,sci.data,hdul["ERR",n].data,hdul["DQ",n].data,x,y,plan)
                        row["state"] = state
                        if value:
                            row.update(value)
                peaks = Counter(tuple(r["peak"]) for r in rows if r["state"]=="MEASURED")
                for row in rows:
                    if row["state"]=="MEASURED" and peaks[tuple(row["peak"])] != 1:
                        row["state"] = "DUPLICATE_PEAK"
                result = fits_holdout(np, rows, plan)
                reports.append(dict(observation=obs, chip=chip, result=result, counts=dict(Counter(r["state"] for r in rows)), rows=rows))
    assert len(reports) == 4 and {r["observation"] for r in reports} == set(plan["observations"])
    data = dict(schema=plan["schema"], protocolSha256=expected, fields=reports,
                absoluteAstrometryCertified=False, nativeExecutions=0, scientificClosures=0)
    raw = (json.dumps(data,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with (output/"riepilogo.json").open("xb") as stream:
        stream.write(raw)
    print(sha256(raw).hexdigest())


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:4]), sys.argv[4])
