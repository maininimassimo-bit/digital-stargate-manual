from contextlib import ExitStack
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys


def load(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Evidence differs: {path}")
    return json.loads(raw)


def checked(path, expected, size_key):
    with path.open("rb") as stream:
        actual = file_digest(stream, "sha256").hexdigest()
    if actual != expected["sha256"] or path.stat().st_size != expected[size_key]:
        raise ValueError(f"FITS differs: {path.name}")
    return path


def main():
    directory, runtime, archive = map(Path, sys.argv[1:])
    sys.path.insert(0, str(runtime))
    import astropy
    from astropy.io import fits
    from astropy.wcs import WCS
    import numpy as np

    dq = archive / "BKL046-N11B-ACS-PSF-DQ-20261203"
    hla = archive / "BKL046-N11B-HST-copertura-continuo-20261203"
    exposures = load(dq / "acquisizione.json", "a66a8e470d4a771faba4e5306c8c684994f6de2435550fe37e4d418618469bfd")
    detector = load(dq / "riscontro.json", "5d7027be61ede5a30e44ee5103c5ef59fd0b6c7b1b3537f083941cf3ce4d558c")
    context = load(dq / "riscontro-contesto.json", "b4e798c07241ad9d6b98908e89528e87f1cb8a894d88d3d985f6cbd2f6ec6e52")
    mosaics = load(hla / "acquisizione.json", "1c6f22073eb77e8f171debc524366f69d71c330a2b1d657e61966c72505b2405")
    prior = load(archive / "BKL046-N11B-HLA-esposizione-PSF-20261203" / "riscontro.json",
                 "75caf583a2d601e4697b180c9713eda97f4b9449acea17b3a9af3a698b2d23d1")
    inputs = {item["name"]: item for item in exposures["products"] if item["band"] in ("f658n", "f660n")}
    mosaic_info = {item["name"]: item for item in mosaics}
    yy, xx = np.mgrid[-13:14, -13:14]
    plane = np.stack([np.ones_like(xx), xx, yy], axis=-1)
    sub = (np.arange(24) + .5) / 24 - .5
    sy, sx = np.meshgrid(sub, sub)
    rr = np.hypot(xx, yy)

    def center(image, valid, grid_x, grid_y):
        radius = np.hypot(grid_x, grid_y)
        ann = (radius >= 6) & (radius <= 10) & valid
        if ann.sum() < 30:
            raise ValueError("Insufficient centroid background")
        core = np.where((radius <= 3) & valid, np.maximum(image - np.median(image[ann]), 0), 0)
        if core.sum() <= 0:
            raise ValueError("No centroid")
        return float((core * grid_x).sum() / core.sum()), float((core * grid_y).sum() / core.sum())

    def flux(image, support):
        ann = (rr >= 6) & (rr <= 10) & support
        if ann.sum() < 30:
            return None
        fit, values = plane[ann], image[ann]
        residual = values - fit @ np.linalg.lstsq(fit, values, rcond=None)[0]
        med = np.median(residual)
        sigma = 1.4826 * np.median(np.abs(residual - med))
        use = abs(residual - med) <= 3 * sigma if sigma > 0 else np.ones(len(values), bool)
        if use.sum() < 30:
            return None
        signal = image - plane @ np.linalg.lstsq(fit[use], values[use], rcond=None)[0]
        dx, dy = center(signal, support, xx, yy)
        dist = (xx[..., None] + sx.ravel() - dx)**2 + (yy[..., None] + sy.ravel() - dy)**2
        fractions = (dist <= 25).mean(axis=-1)
        if not support[fractions > 0].all():
            return None
        total = float(np.sum(np.where(support, signal, 0) * fractions))
        return total if total > 0 else None

    def interpolate(image, valid, x, y):
        bx, by = np.floor(x).astype(int), np.floor(y).astype(int)
        fx, fy = x - bx, y - by
        if min(bx.min(),by.min()) < 0 or bx.max()+1 >= image.shape[1] or by.max()+1 >= image.shape[0]:
            raise ValueError("Output exceeds calibrated detector stamp")
        numerator, weight = np.zeros_like(x), np.zeros_like(x)
        for dx, dy, area in ((0,0,(1-fx)*(1-fy)), (1,0,fx*(1-fy)), (0,1,(1-fx)*fy), (1,1,fx*fy)):
            good = valid[by+dy,bx+dx]
            numerator += area * np.where(good, image[by+dy,bx+dx], 0)
            weight += area * good
        return numerator, weight

    iy, ix = np.indices((8, 8))
    test_image = 3 + 2 * ix - iy
    vx, vy = np.array([3.25]), np.array([4.5])
    valid = np.ones_like(test_image, dtype=bool)
    value, weight = interpolate(test_image, valid, vx, vy)
    np.testing.assert_allclose(value, 3 + 2 * vx - vy)
    np.testing.assert_allclose(weight, 1)
    valid[4,3] = False
    value, weight = interpolate(np.full_like(test_image, 7), valid, vx, vy)
    np.testing.assert_allclose(weight, .625)
    np.testing.assert_allclose(value / weight, 7)

    records = [row for row in context["rows"] if row["mosaic"].endswith(("_f658n.fits","_f660n.fits"))]
    if len(records) != 12 or len(inputs) != 8:
        raise ValueError("Frozen cohort incomplete")
    rows = []
    with ExitStack() as stack:
        frames = {name: stack.enter_context(fits.open(checked(dq / "flc" / name, meta, "byteLength"),
                  memmap=True, do_not_scale_image_data=True)) for name, meta in sorted(inputs.items())}
        products = {name: stack.enter_context(fits.open(checked(hla / name, mosaic_info[name], "bytes"), memmap=True))
                    for name in sorted({record["mosaic"] for record in records})}
        for record in records:
            name, source = record["mosaic"], record["sourceId"]
            visit, band = name.split("_")[2], Path(name).stem.split("_")[-1]
            mosaic = products[name]
            hla_wcs = WCS(mosaic["SCI"].header, mosaic).celestial
            x, y = record["centerPixel"]
            cut = (slice(y-13,y+14),slice(x-13,x+14))
            original = np.asarray(mosaic["SCI"].section[cut], float)
            target_dx, target_dy = center(original, np.isfinite(original), xx, yy)
            cases = [row for row in detector["measures"] if row["sourceId"] == source and
                     row["visit"] == visit and row["band"] == band]
            if {r["file"] for r in cases} != {c["inputImage"].split("[")[0] for c in record["contributingInputs"]} or len(cases) != 2:
                raise ValueError("Historical contributing inputs differ")
            aligned = []
            for row in cases:
                hd = frames[row["file"]]
                scan = row["scans"]["Gaia"]
                if not scan["brightPeakAtPredictedCenter"] or scan["fullWell256Radius7"] or scan["adc2048Radius7"]:
                    raise ValueError("Source quality control failed")
                sci, flag = hd["SCI",scan["chip"]], hd["DQ",scan["chip"]]
                if sci.header["BUNIT"].strip().upper() != "ELECTRONS":
                    raise ValueError("Unexpected FLC units")
                source_x, source_y = scan["x"],scan["y"]
                left, top = round(source_x)-24,round(source_y)-24
                region = (slice(top,top+49),slice(left,left+49))
                image = np.asarray(sci.section[region],float)*sci.header.get("BSCALE",1)+sci.header.get("BZERO",0)
                flags = np.asarray(flag.section[region],int)*flag.header.get("BSCALE",1)+flag.header.get("BZERO",0)
                valid = (flags==0) & np.isfinite(image)
                iy,ix=np.indices(image.shape)
                dx,dy = center(image,valid,ix+left-source_x,iy+top-source_y)
                wcs = WCS(sci.header,hd).celestial
                center_x,center_y = hla_wcs.world_to_pixel(wcs.pixel_to_world(source_x+dx,source_y+dy))
                aligned.append(dict(image=image*float(sci.header["PHOTFLAM"])/float(hd[0].header["EXPTIME"]),
                               valid=valid, left=left,top=top,wcs=wcs, frame=row["file"],
                               offset=(float(center_x-x-target_dx),float(center_y-y-target_dy))))
            cases_out = {}
            for phase_x,phase_y in ((0.,0.),(.25,0.),(-.25,0.),(0.,.25),(0.,-.25)):
                images,weights = [],[]
                for frame in aligned:
                    dx,dy=frame["offset"]
                    sky=hla_wcs.pixel_to_world(x+xx+dx+phase_x,y+yy+dy+phase_y)
                    px,py=frame["wcs"].world_to_pixel(sky)
                    values, weight=interpolate(frame["image"],frame["valid"],px-frame["left"],py-frame["top"])
                    images.append(values)
                    weights.append(weight)
                weights=np.asarray(weights)
                total=weights.sum(axis=0)
                support=np.any(weights>=1-1e-8,axis=0)
                strict=np.all(weights>=1-1e-8,axis=0)
                # Average complete interpolations only, so partially flagged taps cannot bias stellar flux.
                clean=weights>=1-1e-8
                n=clean.sum(axis=0)
                output=np.sum(np.where(clean,np.asarray(images),0),axis=0)/np.maximum(n,1)
                relaxed = {}
                for threshold in (.90, .75):
                    use = weights >= threshold
                    count = use.sum(axis=0)
                    normalized = np.asarray(images) / np.where(weights > 0, weights, 1)
                    estimate = np.sum(np.where(use, normalized, 0), axis=0) / np.maximum(count, 1)
                    relaxed[f"any{int(100*threshold)}"] = flux(estimate, count>0)
                    relaxed[f"both{int(100*threshold)}"] = flux(estimate, count==2)
                cases_out[f"{phase_x:+.2f},{phase_y:+.2f}"]=dict(any=flux(output,support),both=flux(output,strict),
                    coreAny=float(support[rr<=5].mean()),coreBoth=float(strict[rr<=5].mean()),
                    centralTotalWeight=float(total[13,13]), **relaxed)
            rows.append(dict(source=source,filter=band,visit=visit,
                        alignedInputs=[dict(name=f["frame"],offsetPixels=f["offset"]) for f in aligned],cases=cases_out))
    pairs=[]
    for p in prior["pairs"]:
        a,b=sorted([row for row in rows if row["source"]==p["sourceId"] and row["filter"]==p["filter"]],
                   key=lambda row:row["visit"])
        ratios={}
        for key in a["cases"]:
            ratios[key]={kind:b["cases"][key][kind]/a["cases"][key][kind]
                         if a["cases"][key][kind] is not None and b["cases"][key][kind] is not None else None
                         for kind in ("any","both","any90","both90","any75","both75")}
        pairs.append(dict(source=p["sourceId"],filter=p["filter"],ratios=ratios,
                          historicalHlaRatio=p["radii"][-1]["stellarRatio"]))
    with (directory/"riscontro.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(dict(schema="BKL046_N11B_FLC_LOCAL_HLA_GRID_V1",numpy=np.__version__,astropy=astropy.__version__,
                       syntheticBilinearChecksPassed=True,nativeExecutions=0,recreatesHistoricRejection=False,rows=rows,pairs=pairs),out,indent=2,allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()

