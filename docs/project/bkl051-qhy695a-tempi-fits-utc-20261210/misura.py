"""Compute photon-transfer statistics for dark-matched flat pairs."""

import numpy as np


REGIONS = ("full", "centralHalfEachAxis")


def regions(image):
    height, width = image.shape
    return image, image[height // 4:3 * height // 4, width // 4:3 * width // 4]


def pair(left, right):
    if (left.ndim != 2 or left.shape != right.shape or min(left.shape) < 4
            or any(image.dtype.kind != "u" or image.dtype.itemsize != 2 for image in (left, right))):
        raise ValueError("PAIR_UINT16_GEOMETRY")
    endpoints = [[int(np.count_nonzero(image == code)) for code in (0, 65535)]
                 for image in (left, right)]
    measurements = {}
    for label, a, b in zip(REGIONS, regions(left), regions(right), strict=True):
        difference = np.subtract(a, b, dtype=np.int32)
        measurements[label] = {
            "meanAdu": float((a.mean() + b.mean()) / 2),
            "differenceMeanAdu": float(difference.mean()),
            "temporalVarianceAdu2": float(difference.var(ddof=1) / 2),
        }
    return {"endpointCounts": endpoints, "endpointSeen": any(any(counts) for counts in endpoints),
            "regions": measurements}


def level(flat_pairs, dark_pairs):
    if len(flat_pairs) != 2 or len(dark_pairs) != 2:
        raise ValueError("LEVEL_REQUIRES_TWO_PAIRS_PER_KIND")
    endpoint_seen = any(row["endpointSeen"] for row in (*flat_pairs, *dark_pairs))
    data = {}
    for region in REGIONS:
        rows = []
        for flat, dark in zip(flat_pairs, dark_pairs, strict=True):
            flat, dark = flat["regions"][region], dark["regions"][region]
            rows.append({
                "signalAdu": flat["meanAdu"] - dark["meanAdu"],
                "varianceAdu2": flat["temporalVarianceAdu2"] - dark["temporalVarianceAdu2"],
                "flatVarianceAdu2": flat["temporalVarianceAdu2"],
                "darkVarianceAdu2": dark["temporalVarianceAdu2"],
                "flatDifferenceMeanAdu": flat["differenceMeanAdu"],
                "darkDifferenceMeanAdu": dark["differenceMeanAdu"],
            })
        data[region] = rows
    return {"endpointSeen": endpoint_seen, "regions": data}


def fit(levels, shortest_pairs, targets):
    if len(levels) != len(targets) or len(shortest_pairs) != 4:
        raise ValueError("SESSION_FRAME_COUNTS")
    reports = {}
    for region in REGIONS:
        points = []
        for target, row in zip(targets, levels, strict=True):
            values = row["regions"][region]
            points.append({
                "targetFraction": target,
                "signalAdu": float(np.mean([item["signalAdu"] for item in values])),
                "varianceAdu2": float(np.mean([item["varianceAdu2"] for item in values])),
            })
        x = np.array([point["signalAdu"] for point in points])
        y = np.array([point["varianceAdu2"] for point in points])
        ineligible = []
        if any(row["endpointSeen"] for row in levels + shortest_pairs):
            ineligible.append("UINT16_ENDPOINT_PRESENT")
        if not np.all(np.diff(x) > 0) or not np.all(x > 0):
            ineligible.append("NONPOSITIVE_OR_UNORDERED_NET_SIGNAL")
        if not np.all(y > 0):
            ineligible.append("NONPOSITIVE_DARK_SUBTRACTED_VARIANCE")
        bias = [row["regions"][region]["temporalVarianceAdu2"] for row in shortest_pairs]
        result = {"points": points, "shortestPairVariancesAdu2": bias, "fitIneligibleReasons": ineligible}
        if not ineligible:
            x_center = x.mean()
            slope = float((x-x_center) @ (y-y.mean()) / ((x-x_center) @ (x-x_center)))
            intercept = float(y.mean() - slope * x_center)
            origin_slope = float(x @ y / (x @ x))
            if slope <= 0:
                ineligible.append("NONPOSITIVE_FREE_SLOPE")
            else:
                result.update(freeSlopeAduPerElectron=slope, freeInterceptAdu2=intercept,
                              originSlopeAduPerElectron=origin_slope,
                              residualAdu2=(y-(slope*x+intercept)).tolist(),
                              shortestExposureNoiseAdu=float(np.sqrt(np.median(bias))))
        reports[region] = result
    return reports
