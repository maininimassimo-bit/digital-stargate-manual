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
    from scipy.ndimage import gaussian_filter, maximum_filter
    from scipy.optimize import least_squares

    reference = inputs["reference"]
    images = inputs["source_images"]
    old_path = archive / "BKL046-N11B-ACS-PSF-campione-esteso-20261203" / "riscontro.json"
    old_bytes = old_path.read_bytes()
    old_pin = sha256(old_bytes).hexdigest()
    if old_pin != "37a8f93840e386eb5afec192be00628c6110702df8d5b5498713cbc7d1bcc658":
        raise ValueError("Frozen F550M source list changed")
    old = json.loads(old_bytes)
    old_positions = np.asarray([(row["x"],row["y"]) for row in old["records"]])
    selected = []
    summaries = []
    for band,budget in (("F658N",80),("F814W",60)):
        for visit in ("01","02"):
            wcs, image, _, _ = images[visit,band]
            detail = image - gaussian_filter(image,3.)
            top = np.argwhere((detail == maximum_filter(detail,size=17)) & (detail>0))
            top = [(int(y),int(x)) for y,x in top if 18 <= y < image.shape[0]-18 and 18 <= x < image.shape[1]-18]
            top = sorted(top,key=lambda point:detail[point],reverse=True)[:budget]
            summary = dict(visit=visit,band=band,examined=len(top),outsideReference=0,previousCandidate=0,
                           duplicateNew=0,uniqueNew=0)
            for rank,(det_y,det_x) in enumerate(top,1):
                position = np.asarray(reference.world_to_pixel(wcs.pixel_to_world(det_x,det_y)))
                if visit == "02":
                    position -= shift
                if not np.isfinite(position).all() or not (18 <= position[0] < 398 and 18 <= position[1] < 398):
                    summary["outsideReference"] += 1
                    continue
                tag = dict(visit=visit,band=band,rank=rank)
                if (np.linalg.norm(old_positions-position,axis=1) <= 2.5).any():
                    summary["previousCandidate"] += 1
                    continue
                nearby = next((entry for entry in selected if
                               np.linalg.norm(np.asarray([entry["x"],entry["y"]])-position) <= 2.5),None)
                if nearby is not None:
                    nearby["selectedBy"].append(tag)
                    summary["duplicateNew"] += 1
                    continue
                x,y = map(float,position)
                selected.append(dict(x=x,y=y,selectedBy=[tag]))
                summary["uniqueNew"] += 1
            summaries.append(summary)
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
    for candidate in selected:
        x,y = candidate["x"],candidate["y"]
        coords = {"01":reference.pixel_to_world(x,y),
                  "02":reference.pixel_to_world(x+shift[0],y+shift[1])}
        measures = {f"{visit}-{band}":measure(wcs,image,mask,coords[visit])
                    for (visit,band),(wcs,image,mask,_) in images.items()}
        records.append(dict(**candidate,measures=measures))

    keys = sorted(old["bands"])
    all_bands = [record for record in records if all(record["measures"].values())]
    new_counts = {key:sum(record["measures"][key] is not None for record in records) for key in keys}
    pairs = {}
    for band in ("F550M","F658N","F660N","F814W"):
        a,b = f"01-{band}",f"02-{band}"
        changes = [r["measures"][b][2]-r["measures"][a][2] for r in records
                   if r["measures"][a] is not None and r["measures"][b] is not None]
        pairs[band] = dict(newPairs=len(changes),newMedianWidthDeltaArcsec=float(np.median(changes)) if changes else None)
    if sum(s["uniqueNew"] for s in summaries)!=len(records):
        raise ValueError("New source accounting differs")
    result = dict(schema="BKL046_N11B_ACS_PSF_ALTERNATIVE_SOURCE_SELECTION_V1",
                  oldSourceSha256=old_pin,associationRadiusReferencePixels=2.5, selection=summaries,
                  newCandidates=len(records),newBandAccepted=new_counts,newSameFilterPairs=pairs,
                  oldAllBandSources=old["common"],newAllBandSources=len(all_bands),records=records,
                  psfMatchingPerformed=False,physicalFluxQualified=False,nativeExecutions=0)
    with (directory / "riscontro.json").open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")
    print(json.dumps({key: value for key, value in result.items() if key != "records"}))


if __name__ == "__main__":
    main()
