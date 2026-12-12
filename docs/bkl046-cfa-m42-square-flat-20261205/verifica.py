"""Sensitivity of the paired M42 Square measurement to a provisional flat."""
import hashlib
from pathlib import Path
import runpy

ROOT = Path(__file__).parent.parent
PIN = "4e2327d3037e59dcad5c110547b3421afc7746e375853a21c3a17aac4f228f56"
SOURCE = ROOT / "BKL046-CFA-M42-Square-flusso-appaiato-20261205/verifica.py"


def build_flat(np, rawpy, root, entries):
    rows = [row for row in entries.values() if "/flats/" in row["member"]]
    if len(rows) != 5:
        raise ValueError("Flat cohort differs")
    normalized = np.empty((len(rows), 2602, 3908), dtype=np.float32)
    offsets = []
    for frame, row in enumerate(rows):
        if (row["iso"], row["exposureFraction"]) != (100, "25/10"):
            raise ValueError("Flat exposure differs")
        path = root / row["name"]
        if hashlib.sha256(path.read_bytes()).hexdigest() != row["sha256"]:
            raise ValueError("Flat member differs")
        with rawpy.imread(str(path)) as image:
            visible, full = image.raw_image_visible, image.raw_image
            if (image.sizes.top_margin, image.sizes.left_margin, visible.shape) != (18, 30, (2602, 3908)):
                raise ValueError("Masked margin differs")
            offsets.append([])
            for y, x in ((0,0), (0,1), (1,0), (1,1)):
                first = np.median(full[18+y:2620:2, 4+x:16:2])
                second = np.median(full[18+y:2620:2, 16+x:28:2])
                offset = (first+second)/2
                level = np.median(visible[1236+y:1332:2, 1900+x:1996:2])-offset
                if level <= 0:
                    raise ValueError("Invalid central flat level")
                pixels = visible[y::2,x::2]
                normalized[frame,y::2,x::2] = np.where(
                    pixels < image.white_level-16, (pixels.astype(np.float32)-offset)/level, np.nan)
                offsets[-1].append([float(first), float(second), float(level)])
    result = np.empty(normalized.shape[1:], dtype=np.float32)
    for begin in range(0, 2602, 32):
        result[begin:begin+32] = np.median(normalized[:,begin:begin+32], axis=0)
    good = np.isfinite(result) & (result > .25) & (result < 4)
    if not good.any():
        raise ValueError("Invalid flat")
    report = {"frames": len(rows), "regionMediansAndNormalizationAdu": offsets,
              "rejectedDetectorPixels": int((~good).sum()),
              "acceptedSensitivityRange": [float(result[good].min()), float(result[good].max())],
              "matchedDarkFlatAvailable": False}
    return np.where(good, result, np.nan), report


def variation(np, cube, aperture, sky, held):
    results = {}
    for i, channel in enumerate("RGB"):
        shared = np.logical_and.reduce([pair[1][:,i] > 1e-14 for pair in cube.values()])
        without, with_flat = [], []
        for j in np.flatnonzero(held):
            crop, bg = shared[j]&aperture, shared[j]&sky
            if crop.sum()<.98*aperture.sum() or bg.sum()<.98*sky.sum():
                continue
            values = {}
            for key, (flux, weight) in cube.items():
                sample = flux[j,i,crop]/weight[j,i,crop]
                background = np.median(flux[j,i,bg]/weight[j,i,bg])
                values[key] = (sample-background).sum()
            if any(not np.isfinite(v) or v<=0 for v in values.values()):
                continue
            without.append(100*(values[.7,False]/values[1.,False]-1))
            with_flat.append(100*(values[.7,True]/values[1.,True]-1))
        if not without:
            raise ValueError("No shared positive cohort")
        a,b = np.asarray(without), np.asarray(with_flat)
        results[channel] = {"shared": len(a), "maxAbsWithoutPercent": float(np.max(np.abs(a))),
                            "maxAbsWithPercent": float(np.max(np.abs(b))),
                            "maxChangePercentagePoints": float(np.max(np.abs(b-a))),
                            "signFlips": int(np.count_nonzero(a*b<0))}
    return results


def main():
    raw = SOURCE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != PIN:
        raise ValueError("Analysis method pin differs")
    replacements = (
        ("width, x0, y0):", "width, x0, y0, flat):"),
        ("    labels=(x+y)%2", """    if flat is not None:
        sensitivity=flat[y_clip,x_clip]
        valid &= np.isfinite(sensitivity)
        values=np.divide(values,sensitivity,out=np.zeros_like(values),where=valid)
    labels=(x+y)%2"""),
        ("    totals={k:[np.zeros((44,3,len(x))),np.zeros((44,3,len(x)))] for k in (.7,1.0)}",
         """    flat,flat_report=build_flat(np,rawpy,DATA,entries)
    totals={(width,calibrated):[np.zeros((44,3,len(x))),np.zeros((44,3,len(x)))]
            for width in (.7,1.0) for calibrated in (False,True)}"""),
        ("for width,(flux,weight) in totals.items():", "for (width,calibrated),(flux,weight) in totals.items():"),
        ("int(image.white_level),width,x,y)", "int(image.white_level),width,x,y,flat if calibrated else None)"),
        ("quantify(np,totals[.7],totals[1.0],aperture,sky,held)", "variation(np,totals,aperture,sky,held)"),
        ("BKL046_M42_SQUARE_PAIRED_APERTURE_FLUX_V1", "BKL046_M42_SQUARE_PROVISIONAL_FLAT_V1"),
        ("results=result,flatApplied=False,photometricReferenceIndependent=False,",
         "results=result,flat=flat_report,flatQualified=False,photometricReferenceIndependent=False,"),
    )
    source = raw.decode("utf-8")
    for before, after in replacements:
        if source.count(before)!=1:
            raise ValueError("Pinned transform anchor differs")
        source=source.replace(before,after)
    scope = {"__file__":str(SOURCE), "__name__":"pinned_flux_geometry",
             "build_flat":build_flat, "variation":variation}
    exec(compile(source,str(SOURCE),"exec"),scope)
    scope["main"]()


if __name__=="__main__":
    main()