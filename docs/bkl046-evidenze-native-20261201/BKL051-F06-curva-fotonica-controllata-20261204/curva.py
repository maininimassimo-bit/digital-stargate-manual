"""Measure photon-transfer diagnostics from admitted same-level raw pairs."""
import math


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def paired(first, second, np, rails):
    need(first.shape == second.shape and first.ndim == 2 and first.size >= 2,
         "F06_PIXEL_GEOMETRY")
    need(first.dtype.kind == second.dtype.kind == "u", "F06_RAW_UNSIGNED")
    lower, upper = rails
    minimum = min(int(first.min()), int(second.min()))
    maximum = max(int(first.max()), int(second.max()))
    need(lower <= minimum <= maximum <= upper, "F06_PIXELS_OUTSIDE_RAILS")
    first = first.astype(np.float64)
    second = second.astype(np.float64)
    first_mean, second_mean = float(first.mean()), float(second.mean())
    diff = first - second
    return dict(mean=(first_mean+second_mean)/2,
                temporalVariance=float(np.var(diff, ddof=0)/2),
                pairMeanDifference=abs(first_mean-second_mean),
                lowerCount=int(np.count_nonzero(first == lower)+np.count_nonzero(second == lower)),
                upperCount=int(np.count_nonzero(first == upper)+np.count_nonzero(second == upper)),
                samples=int(first.size+second.size))


def fit_line(x, y, np):
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    need(x.ndim == 1 and x.shape == y.shape and x.size >= 3 and len(set(x)) == x.size
         and np.isfinite(x).all() and np.isfinite(y).all(), "F06_FIT_POINTS")
    dx, dy = x-x.mean(), y-y.mean()
    slope = float((dx @ dy)/(dx @ dx))
    intercept = float(y.mean()-slope*x.mean())
    residual = y - (intercept+slope*x)
    return dict(slope=slope, intercept=intercept, residuals=[float(value) for value in residual])


def aggregate(items, np):
    need(bool(items), "F06_PAIRS_EMPTY")
    return dict(mean=float(np.mean([row["mean"] for row in items])),
                temporalVariance=float(np.mean([row["temporalVariance"] for row in items])),
                maximumPairMeanDifference=max(row["pairMeanDifference"] for row in items),
                lowerFraction=sum(row["lowerCount"] for row in items)/sum(row["samples"] for row in items),
                upperFraction=sum(row["upperCount"] for row in items)/sum(row["samples"] for row in items))


def measure_session(levels, *, fit_indices, np, rails):
    """Pairs are selected by validated source identity before loading the arrays."""
    need(len(levels) >= 3 and len(fit_indices) >= 3 and
         tuple(sorted(set(fit_indices))) == tuple(fit_indices)
         and all(type(index) is int and 0 <= index < len(levels) for index in fit_indices), "F06_FIT_RANGE")
    rows = []
    spatial_shape = None
    for level in levels:
        seconds = float(level["seconds"])
        need(math.isfinite(seconds) and seconds > 0 and
             (not rows or seconds > rows[-1]["seconds"]), "F06_DURATION_ORDER")
        pair_results = {}
        for kind in ("flat", "dark"):
            results = []
            for first,second in level[kind]:
                if spatial_shape is None:
                    spatial_shape = first.shape
                need(first.shape == spatial_shape and second.shape == spatial_shape, "F06_PIXEL_GEOMETRY")
                results.append(paired(first, second, np, rails))
            pair_results[kind] = aggregate(results, np)
        flat, dark = pair_results["flat"], pair_results["dark"]
        rows.append(dict(seconds=seconds, signalADU=flat["mean"]-dark["mean"],
                         lightVarianceADU2=flat["temporalVariance"]-dark["temporalVariance"],
                         flat=flat, dark=dark))
    fit = [rows[index] for index in fit_indices]
    need(all(row["signalADU"] > 0 and row["lightVarianceADU2"] > 0 for row in fit), "F06_NONPOSITIVE_NET")
    seconds = [row["seconds"] for row in fit]
    signal = [row["signalADU"] for row in fit]
    need(all(first < second for first,second in zip(signal,signal[1:])), "F06_SIGNAL_ORDER")
    linear = fit_line(seconds, signal, np)
    transfer = fit_line(signal, [row["lightVarianceADU2"] for row in fit], np)
    need(linear["slope"] > 0 and transfer["slope"] > 0, "F06_NONPOSITIVE_GAIN")
    dark_fit = fit_line(seconds, [row["dark"]["temporalVariance"] for row in fit], np)
    gain = transfer["slope"]
    span = linear["slope"] * (seconds[-1]-seconds[0])
    return dict(rows=rows, fitIndices=list(fit_indices), signalVsTime=linear, netVarianceVsSignal=transfer,
                maxFitLinearityResidualPercentOfSpan=100*max(map(abs,linear["residuals"]))/span,
                gainADUPerElectron=gain, gainElectronsPerADU=1/gain, darkVarianceVsTime=dark_fit,
                extrapolatedZeroExposureNoiseIncludingQuantizationElectrons=
                    math.sqrt(dark_fit["intercept"])/gain if dark_fit["intercept"] >= 0 else None)


def compare_sessions(first, second):
    need(first["fitIndices"] == second["fitIndices"] and
         [row["seconds"] for row in first["rows"]] == [row["seconds"] for row in second["rows"]],
         "F06_SESSION_SCHEDULE")
    gain_a, gain_b = (session["gainADUPerElectron"] for session in (first,second))
    return dict(gainDifferenceSymmetricPercent=200*abs(gain_b-gain_a)/(gain_a+gain_b),
                firstGainADUPerElectron=gain_a, secondGainADUPerElectron=gain_b)
