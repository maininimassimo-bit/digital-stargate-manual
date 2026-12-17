"""Inject paired observed MUSE H-alpha morphologies into the frozen ZTF pixel bank."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

RULES = ("unmasked", "twoOfThree", "threeOfThree")

DRIVER = "7e6d286cf6124da4d8bb00443478c1619005104b65c740820215f371902fb687"
MUSE = "a7e6a4e3f35bfe8caf20e24a3b512e8798484a202551790875e00f65a7bf543d"
GEOMETRY = "2ae2c8e61d138fe6cb31f5f9c5a9548cf5842bd1f4622d2ee173484e40d5c71d"
ACQUISITION = "a0ab1c2474105059e1b89c01e6c5ab68365bfa0c2ebcf71a52494a280cc958ec"
CONSENSUS = "caaef4638e612084bf8c517dec3edddec9ca2f4894eabb8a4bf6ffc428e6f02a"


def read(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"{path.name}: pin differs")
    return value


def line_grid(np, fits, WCS, path, sky, shape):
    with fits.open(path, memmap=True) as images:
        data, var = images["DATA"], images["STAT"]
        h = data.header
        if (images[0].header["INSTRUME"], images[0].header["SPECSYS"], h["CTYPE3"]) != (
                "MUSE", "BARYCENT", "AWAV") or h["CUNIT3"].casefold() not in ("angstrom", "ang"):
            raise ValueError("Spectral coordinates")
        inc = h.get("CD3_3", h.get("CDELT3"))
        wave = h["CRVAL3"] + (np.arange(data.shape[0])+1-h["CRPIX3"])*inc
        blue, red, line = ((wave >= a) & (wave <= b) for a,b in ((6554,6560),(6575,6581),(6563,6574)))
        if min(blue.sum(), red.sum(), line.sum()) < 2 or inc <= 0 or data.shape != var.shape:
            raise ValueError("Spectral support")
        xx, yy = WCS(h).celestial.world_to_pixel(sky)
        flat_x, flat_y = xx.ravel(), yy.ravel()
        if not (np.isfinite(flat_x).all() and np.isfinite(flat_y).all()):
            raise ValueError("Nonfinite grid")
        x, y = np.rint(flat_x).astype(int), np.rint(flat_y).astype(int)
        okay = (x >= 0) & (y >= 0) & (x < data.shape[2]) & (y < data.shape[1])
        ids = np.flatnonzero(okay)
        use = blue | red | line
        idx = np.flatnonzero(use)[:,None], y[ids][None,:], x[ids][None,:]
        z, v = data.data[idx].astype(float), var.data[idx].astype(float)
        valid = np.isfinite(z).all(axis=0) & np.isfinite(v).all(axis=0) & (v > 0).all(axis=0)
        basis = np.column_stack((np.ones(int(use.sum())), wave[use]-6568))
        side = (blue|red)[use]
        line_mask = line[use]
        coeff = np.linalg.lstsq(basis[side], z[side][:,valid], rcond=None)[0]
        signal = (z[line_mask][:,valid]-basis[line_mask]@coeff).sum(axis=0)*inc
        image = np.full(x.shape, np.nan)
        image[ids[valid]] = signal
        return image.reshape(shape)


def templates(np, physical, data_root):
    from astropy import units as u
    from astropy.coordinates import SkyCoord
    from astropy.io import fits
    from astropy.wcs import WCS

    centers = json.loads(read(physical/"BKL046-30Dor-MUSE-cubo-ESO-20261203"/"riscontro.json", MUSE))
    positions = {tuple(r["musePixel"]): r for r in centers["rows"]}
    geo = json.loads(read(physical/"BKL046-30Dor-Nuove-Aperture-Copertura-20261207"/"riscontro.json", GEOMETRY))
    manifest = json.loads(read(data_root/"acquisizione.json", ACQUISITION))
    files = {r["label"]: r for r in manifest}
    axes = np.linspace(-4., 4., 21)
    xx, yy = np.meshgrid(axes, axes)
    radius_grid = np.hypot(xx, yy)
    weight = np.clip((4.-radius_grid)/.8, 0, 1)
    results, details = {}, {}
    for radius in (3, 5):
        number = geo["selected"][f"WFC3DeMCELS/{radius}"]["candidate"]
        seed, dx, dy, _, retained = geo["candidates"][number]
        if not retained:
            raise ValueError("Aperture was not retained")
        row = positions[tuple(seed)]
        start = SkyCoord(row["ra"], row["dec"], unit="deg")
        sky = SkyCoord(lon=(xx+dx)*u.arcsec, lat=(yy+dy)*u.arcsec, frame=start.skyoffset_frame()).icrs
        maps = {}
        for label in ("A818","A785"):
            entry = files[label]
            path = data_root/entry["leaf"]
            if len(read(path, entry["sha256"])) != entry["bytes"]:
                raise ValueError("Unexpected MUSE file length")
            maps[label] = line_grid(np, fits, WCS, path, sky, xx.shape)
        shared = np.isfinite(maps["A818"]) & np.isfinite(maps["A785"])
        rim = shared & (radius_grid >= 3.4) & (radius_grid <= 4.)
        if shared.mean() < .9 or rim.sum() < 12:
            details[str(radius)] = dict(state="INSUFFICIENT_SOURCE_SUPPORT", candidate=number,
                                        commonPixels=int(shared.sum()))
            continue
        profiles = {}
        for label, image in maps.items():
            shape = np.where(shared, np.maximum(image-np.median(image[rim]), 0.)*weight, 0.)
            if shape.max() <= 0:
                raise ValueError("Empty emission template")
            normalized = shape/shape.max()
            profiles[label] = normalized
            results[f"r{radius}-{label}"] = normalized
        a, b = (profiles[k][shared] for k in ("A818", "A785"))
        details[str(radius)] = dict(state="READY", candidate=number, commonPixels=int(shared.sum()),
            rimPixels=int(rim.sum()), pairedCorrelation=float(np.corrcoef(a,b)[0,1]),
            pairedRelativeL2=float(np.linalg.norm(a-b)/np.linalg.norm((a+b)/2)))
    return results, details


def sample(np, grid, x, y, center):
    # Bilinear interpolation of the normalized, tapered morphology.
    u, v = ((np.asarray(coordinate)-origin)/25.6 + 10 for coordinate, origin in zip((x,y),center,strict=True))
    inside = (u >= 0) & (v >= 0) & (u < 20) & (v < 20)
    j = np.floor(np.where(inside,u,0)).astype(int)
    i = np.floor(np.where(inside,v,0)).astype(int)
    du, dv = u-j, v-i
    return np.where(inside, (1-du)*(1-dv)*grid[i,j]+du*(1-dv)*grid[i,j+1]+
                    (1-du)*dv*grid[i+1,j]+du*dv*grid[i+1,j+1], 0.)


def evaluate(visits, baseline, env, unanimous, profiles):
    np = env["np"]
    tools = env["tools"]
    x, y, common, nights, _ = tools["maps"](visits)
    xs, ys = x[common], y[common]
    if len(common) != baseline["commonCells"] or [v[0] for v in visits] != baseline["nightIds"]:
        raise ValueError("Field or support changed")
    design = tools["plane_basis"](xs, ys)
    original = np.asarray([[np.median(n[i][1]) for i in common] for n in nights])
    zero = np.zeros_like(original, dtype=bool)
    masks = (lambda *_: zero, env["env"]["three_night_masks"], unanimous)
    older = [fn(original, design, xs, ys) for fn in masks]
    residual = env["env"]["residual"]
    results = {}
    locations = [(label, baseline["cases"][f"{label}/160px"]["centerXY"])
                 for label in ("commonCenter", "commonLowX")]
    for label, grid in profiles.items():
        rows = []
        for location, center in locations:
            expected = sample(np, grid, xs, ys, center)
            full = sample(np, grid, x, y, center)
            ap, full_ap = (v >= np.exp(-2.) for v in (expected, full))
            coverage = float(expected[ap].sum()/full[full_ap].sum()) if full_ap.any() else 0.
            for amp in tools["AMPLITUDES"]:
                if ap.sum() < 4:
                    rows.extend(dict(location=location, amplitude=amp, night=visit[0],
                        state="APERTURE_SUPPORT_INSUFFICIENT", cells=int(ap.sum()), coverage=coverage) for visit in visits)
                    continue
                injected = np.asarray([[np.median(raw + amp*sample(np, grid, *xy, center))
                                        for xy, raw in (n[i] for i in common)] for n in nights])
                delta = injected-original
                if delta.min() < -1e-10 or delta.max() > amp+1e-10:
                    raise ValueError("Invalid median increment")
                newer = [fn(injected, design, xs, ys) for fn in masks]
                for hold, visit in enumerate(visits):
                    signal = delta[hold, ap]
                    if signal.sum() <= 0:
                        raise ValueError("Empty observed template in aperture")
                    metrics = {}
                    for rule, before, after in zip(RULES, older, newer, strict=True):
                        blank = residual(original[hold], design, after[hold])
                        base = residual(original[hold], design, before[hold])
                        filtered = residual(delta[hold], design, after[hold])
                        if blank is None or base is None or filtered is None:
                            break
                        offset = float((blank-base)[ap].sum()/signal.sum())
                        flux = float(filtered[ap].sum()/signal.sum())
                        l2 = float(np.linalg.norm(filtered[ap]-signal)/np.linalg.norm(signal))
                        joint = abs(flux-1) <= .05 and l2 <= .05
                        metrics[rule] = dict(offset=offset, flux=flux, l2=l2, joint=joint,
                                             jointAndOffset=joint and abs(offset) <= .05)
                    state = "MEASURED" if len(metrics) == len(RULES) else "TRAINING_SUPPORT_INSUFFICIENT"
                    rows.append(dict(location=location, amplitude=amp, night=visit[0], cells=int(ap.sum()),
                                     coverage=coverage, state=state, rules=metrics))
        ok = [r for r in rows if r["state"] == "MEASURED"]
        results[label] = dict(rows=rows, measured=len(ok), rejected=len(rows)-len(ok), counts={
            rule: sum(r["rules"][rule]["jointAndOffset"] for r in ok) for rule in RULES})
    return results


def main(source, previous, runtime, injection, mask, cygnus, donor, consensus, morphology, physical, muse, work):
    sys.path.insert(0,str(runtime))
    import numpy as np
    # Import the frozen field/geometry loader, keeping its pins and proposed mask unchanged.
    path = morphology / "morfologie.py"
    read(path, DRIVER)
    ops = runpy.run_path(str(path))
    env = ops["helpers"](source, previous, runtime, injection, mask, cygnus, donor, work)
    py = consensus / "accordo.py"
    read(py, CONSENSUS)
    unanimous = runpy.run_path(str(py))["new_rule"](np, mask / "maschera.py")
    profiles, details = templates(np, physical, muse)
    results = {}
    for field in ("Orion", "M20", "Cygnus"):
        external = field == "Cygnus"
        acquisition = env["third_acq"] if external else env["tools"]["acquisition"]
        visits = env["load_field"](cygnus if external else source, field, acquisition)
        base = env["third"]["baselineInjections"] if external else env["env"]["baseline"]["fields"][field]
        results[field] = evaluate(visits, base, env, unanimous, profiles)
    return dict(schema="BKL046_ZTF_OBSERVED_MUSE_MORPHOLOGY_INJECTION_V1", fields=results, templates=details,
                normalizesObservedMorphologies=True, usesPhysicalCrossInstrumentScale=False,
                nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    print(json.dumps(main(*(Path(k) for k in sys.argv[1:])), indent=2, sort_keys=True, allow_nan=False))
