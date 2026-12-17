"""Compare exact IRSA flats across independent observation windows on one readout."""
from hashlib import sha256
from io import BytesIO
from itertools import combinations
import json
from pathlib import Path
import sys

SCALES = (64, 256)


def calculate(data, np):
    common = np.isfinite(data).all(axis=0) & (data > 0).all(axis=0)
    if np.count_nonzero(common) < common.size * 0.8:
        raise ValueError("Insufficient common positive finite response")
    centers = np.median(data[:, common], axis=1)
    normalized = data[:, common] / centers[:, None]
    tiles = {}
    height, width = common.shape
    for size in SCALES:
        rows, cols = height//size, width//size
        cover = common[:rows*size, :cols*size].reshape(rows,size,cols,size).sum(axis=(1,3))
        qualified = np.argwhere(cover >= 0.8 * size**2)
        if not len(qualified):
            raise ValueError("Cell support is empty")
        samples = []
        for y, x in qualified * size:
            region = slice(y, y+size), slice(x, x+size)
            samples.append(np.median(data[:, region[0], region[1]][:, common[region]], axis=1) / centers)
        tiles[str(size)] = np.asarray(samples).T
    return common, centers, normalized, tiles


def quantify(left, right, np):
    delta = (right/left - 1) * 100
    return {"signedMedianPct": float(np.median(delta)),
            "absoluteQuantiles50_90_99Pct": np.percentile(abs(delta), (50,90,99)).tolist(),
            "withinPoint1PctFraction": float(np.mean(abs(delta) <= 0.1)), "samples": delta.size}


def self_test(np):
    flat = np.ones((2,256,256),dtype=float)
    flat[1] *= 2
    flat[1,:64,:64] *= 1.01
    common, medians, pixels, cells = calculate(flat,np)
    assert np.all(common) and medians.tolist() == [1,2]
    first = quantify(pixels[0],pixels[1],np)
    assert first["absoluteQuantiles50_90_99Pct"][0] == 0
    assert np.isclose(first["absoluteQuantiles50_90_99Pct"][-1],1)
    assert np.isclose(quantify(cells["64"][0],cells["64"][1],np)["absoluteQuantiles50_90_99Pct"][-1],.85)


def main(root, runtime, receipt_name, acquisition_pin, output):
    sys.path.insert(0,str(runtime))
    from astropy.io import fits
    import numpy as np
    if np.__version__ != "2.3.5":
        raise ValueError("Unexpected scientific runtime")
    raw = (root/receipt_name).read_bytes()
    if sha256(raw).hexdigest() != acquisition_pin:
        raise ValueError("Acquisition receipt differs")
    acquisition = json.loads(raw)
    receipts = acquisition["calibrations"]
    omitted = sorted(acquisition.get("failed", {}))
    if (len(receipts) < 3 or len(receipts)+len(omitted) != 8
            or len({row["calibrationId"] for row in receipts}) != len(receipts)
            or not all(row["fitsObservingRosterVerified"] for row in receipts)):
        raise ValueError("Calibration domain differs")
    self_test(np)
    images = []
    for row in receipts:
        raw = (root/row["file"]).read_bytes()
        if sha256(raw).hexdigest() != row["sha256"] or len(raw) != row["bytes"]:
            raise ValueError("Calibration bytes differ")
        image = fits.getdata(BytesIO(raw),memmap=False)
        if list(image.shape) != row["geometry"]:
            raise ValueError("Calibration geometry differs")
        images.append(image)
    common, medians, pixels, cells = calculate(np.stack(images),np)
    results = []
    for i, j in combinations(range(len(receipts)), 2):
        results.append({"first": receipts[i]["date"], "second": receipts[j]["date"],
                        "fields": [receipts[i]["field"], receipts[j]["field"]],
                        "pixels": quantify(pixels[i],pixels[j],np),
                        "cellMedians": {key: quantify(rows[i],rows[j],np) for key,rows in cells.items()}})
    summaries = {}
    for key in ("pixels",*map(str,SCALES)):
        p90 = [(row["pixels"] if key == "pixels" else row["cellMedians"][key])["absoluteQuantiles50_90_99Pct"][1]
               for row in results]
        worst = results[int(np.argmax(p90))]
        summaries[key] = {"pairP90MinMedianMaxPct": np.percentile(p90,[0,50,100]).tolist(),
                          "worstPair": [worst["first"],worst["second"]]}
    report = {"schema": "BKL046_ZTF_CALIBRATION_FLAT_REPEATABILITY_V1",
              "acquisitionSha256": acquisition_pin, "geometry": list(common.shape),
              "commonPositiveFinitePixels": int(common.sum()), "totalPixels": common.size,
              "perFlatNormalization": medians.tolist(), "mask": "Same positive finite pixels in every observed flat",
              "calibrationQualityMaskApplied": False, "plannedCount": 8, "observedCount": len(receipts),
              "omittedCalibrationDates": omitted,
              "absoluteGainMeasured": False, "postCalibrationScienceResidualMeasured": False,
              "comparisons": results,"summaries": summaries,"nativeExecutions":0,"scientificClosures":0}
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(report, writer, sort_keys=True, indent=2, allow_nan=False)
        writer.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4], Path(sys.argv[5]))
