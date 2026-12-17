from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys


SHAPE = (4094, 2046)
PLAN_SHA256 = "51a346d4322520a77f3a1b817d71077914f68610396d025af1c7590fc68a6b34"


def main():
    directory, runtime, root = map(Path, sys.argv[1:])
    sys.path.insert(0, str(runtime))
    import astropy
    from astropy.io import fits
    import numpy as np

    assets = root / "BKL046-MARS-DECam-ingressi-piano-20261203"
    plan_bytes = (assets / "piano-candidato.json").read_bytes()
    if sha256(plan_bytes).hexdigest() != PLAN_SHA256:
        raise ValueError("Frozen DECam plan differs")
    plan = json.loads(plan_bytes)
    if plan["fieldOrder"] != ["Orion", "M20"]:
        raise ValueError("Unexpected frame order")

    x_edges = np.linspace(0, SHAPE[1], 9, dtype=int)
    y_edges = np.linspace(0, SHAPE[0], 17, dtype=int)
    yy, xx = np.meshgrid(np.arange(16), np.arange(8), indexing="ij")
    x_mid = (x_edges[:-1] + x_edges[1:] - 1) / 2 / (SHAPE[1] - 1)
    y_mid = (y_edges[:-1] + y_edges[1:] - 1) / 2 / (SHAPE[0] - 1)
    columns = np.stack([np.ones_like(xx), x_mid[xx] - .5, y_mid[yy] - .5], axis=-1)
    groups = (yy % 2)*2 + xx % 2

    def medians(image):
        return np.asarray([[np.median(image[y0:y1, x0:x1])
            for x0,x1 in zip(x_edges[:-1],x_edges[1:],strict=True)]
            for y0,y1 in zip(y_edges[:-1],y_edges[1:],strict=True)])

    def plane(values, support):
        return np.linalg.lstsq(columns[support],values[support],rcond=None)[0]

    def summarize(reference, transformed):
        delta = transformed-reference
        all_cells = np.ones_like(reference,dtype=bool)
        g1,g2 = plane(reference,all_cells)[1:],plane(transformed,all_cells)[1:]
        angle = float(np.degrees(np.arctan2(g1[0]*g2[1]-g1[1]*g2[0],g1@g2)))
        held = []
        for fold in range(4):
            training,test = groups!=fold,groups==fold
            change = plane(transformed,training)-plane(reference,training)
            held.append(dict(fold=fold,train=int(training.sum()),test=int(test.sum()),
                predictedDifferenceCoefficients=change.tolist(),
                heldOutMedianAbsoluteDifference=float(np.median(np.abs(delta[test]))),
                heldOutMedianAbsoluteErrorOfDifferencePlane=float(np.median(np.abs(delta[test]-columns[test]@change)))))
        return dict(medianAbsoluteTileShift=float(np.median(np.abs(delta))),
            maxAbsoluteTileShift=float(np.max(np.abs(delta))),changedTiles=int(np.count_nonzero(delta)),
            sourceGradient=g1.tolist(),transformedGradient=g2.tolist(),rotationDegrees=angle,
            gradientNormRatio=float(np.linalg.norm(g2)/np.linalg.norm(g1)),holdouts=held)

    ideal = 180 + 37 * np.arange(SHAPE[1])[None, :] / (SHAPE[1] - 1) - 25 * np.arange(SHAPE[0])[:, None] / (SHAPE[0] - 1)
    fit = plane(medians(ideal),np.ones_like(xx,dtype=bool))
    np.testing.assert_allclose(fit[1:], [37, -25], atol=1e-10)
    del ideal

    results = {}
    for field in plan["fieldOrder"]:
        declared = plan["fields"][field]
        name = Path(declared["fits"]["path"]).name
        path = assets / name
        with path.open("rb") as stream:
            digest = file_digest(stream, "sha256").hexdigest()
        if path.stat().st_size != declared["fits"]["byteLength"] or digest != declared["fits"]["sha256"]:
            raise ValueError(f"Frozen FITS differs: {name}")
        with fits.open(path,memmap=True) as hd:
            if len(hd) != 1 or hd[0].verify_checksum() != 1 or hd[0].verify_datasum() != 1:
                raise ValueError("FITS checksum failure")
            pixels = hd[0].data
            if pixels.shape != SHAPE or not np.isfinite(pixels).all() or hd[0].header["BITPIX"] != -32:
                raise ValueError("Unexpected FITS samples")
            if not all(float(pixels[y,x]) == value for x,y,value in declared["samples"]):
                raise ValueError("Sentinel mismatch")
            reference = medians(pixels)
            altered = medians(np.maximum(pixels,0))
            if np.any(altered < reference) or np.any(altered < 0):
                raise ValueError("Zero-floor comparison violates monotonicity")
            results[field] = dict(inputSha256=digest, totalPixels=pixels.size,
                negativePixels=int(np.count_nonzero(pixels<0)),median=float(np.median(pixels)),
                zeroFloorMedian=float(np.median(np.maximum(pixels,0))),
                tilesWithNegativeMedian=int(np.count_nonzero(reference<0)),rawTileMedians=reference.tolist(),
                zeroFloorTileMedians=altered.tolist(),zeroFloorEffect=summarize(reference,altered))
    if results["M20"]["negativePixels"] or results["M20"]["zeroFloorEffect"]["changedTiles"]:
        raise ValueError("M20 clipping control changed")
    result = dict(schema="BKL046_DECAM_MGC_SIGNED_INPUT_CONTROL_V1",planSha256=PLAN_SHA256,
        astropy=astropy.__version__,numpy=np.__version__,tileBoundaries=dict(x=x_edges.tolist(),y=y_edges.tolist()),
        syntheticPlaneCheck=True,fields=results,nativeExecutions=0,scientificClosures=0)
    with (directory/"riscontro.json").open("x", encoding="utf-8",newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()

