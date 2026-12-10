import hashlib
import json
from pathlib import Path
import sys


def require(condition, label):
    if not condition:
        raise ValueError(label)


def pinned(path, expected):
    buf = path.read_bytes()
    require(hashlib.sha256(buf).hexdigest() == expected.lower(), path.name)
    return buf


def replace_once(source, old, new):
    require(source.count(old) == 1, "observer anchor")
    return source.replace(old, new)


def expected(np, cols, weights, var):
    """E[mean((z - mean(z))**2)] for independent pixel noise and linear z."""
    n = len(cols)
    require(n > 0 and cols.shape == weights.shape == var.shape, "matrix shape")
    shot_mean = np.mean(np.sum(weights**2 * var, axis=1))
    unique, first, visit = np.unique(cols, return_inverse=True, return_index=True)
    net = np.bincount(visit.ravel(), weights=weights.ravel(), minlength=len(unique))
    shot_of_mean = np.dot(net**2, var.ravel()[first]) / n**2
    unit_mean = np.mean(np.sum(weights**2, axis=1))
    unit_of_mean = np.dot(net, net) / n**2
    return float(shot_mean - shot_of_mean), float(unit_mean - unit_of_mean)


def transfer(np, geometry, offsets, points, good, actual):
    matches, norm, origin_x, origin_y, image, gain = geometry
    count = len(origin_x)
    columns = {}
    signs = (.5,-.5,-.5,.5)
    sources = {i:sign for i,sign in zip(points, signs, strict=True)}
    for dx,dy,weight,indices in matches:
        corner, sample = np.divmod(indices, count)
        in_scope = good[sample]
        corner, sample = corner[in_scope], sample[in_scope]
        for i, sign in sources.items():
            selection = corner == i
            ss = sample[selection]
            off_x,off_y=offsets[i]
            key = dx+off_x,dy+off_y
            if key not in columns:
                columns[key] = np.zeros(count)
            coefficients = columns[key]
            require(np.all(norm[i,ss] > 0), "masked weights")
            coefficients[ss] += sign * weight / norm[i,ss]
    require(columns, "empty response")
    selected = np.flatnonzero(good)
    ids, values, coefs = [], [], []
    reconstruction = np.zeros(len(selected))
    height,width=image.shape
    for (dx,dy), coefficients in sorted(columns.items()):
        coeff = coefficients[selected]
        x,y = origin_x[selected]+dx,origin_y[selected]+dy
        valid = (x>=0)&(x<width)&(y>=0)&(y<height)
        require(np.all(valid | (coeff == 0)), "nonzero out-of-frame")
        x,y=np.where(valid,x,0),np.where(valid,y,0)
        ids.append(y*width+x)
        pixel = np.asarray(image[y,x],float)
        reconstruction += coeff * np.where(np.isfinite(pixel),pixel,0)
        var = np.maximum(pixel,0) / gain
        require(np.all(np.isfinite(var) | (coeff == 0)), "nonfinite source variance")
        values.append(np.where(np.isfinite(var),var,0))
        coefs.append(coeff)
    require(np.max(np.abs(reconstruction - actual[good])) < 1e-8, "observed stencil reproduction")
    weights = np.array(coefs).T
    require(np.max(np.abs(weights.sum(axis=1))) < 1e-10, "constant rejection")
    return expected(np, np.array(ids).T, weights, np.array(values).T)


def main(root, data, model, cross, cross_local, reference, noise, local, previous, output):
    raw = (root / "protocollo.json").read_bytes()
    config = json.loads(raw)
    parent_report = pinned(previous / "riscontro.json", config["parentReportSha256"])
    old = json.loads(pinned(previous / "protocollo.json",config["parentProtocolSha256"]))
    cross_code = cross / "misura.py"
    source = pinned(cross_code,old["crossCodeSha256"]).decode()
    source = replace_once(source, "        mass[here[good]] += weight",
        "        mass[here[good]] += weight\n        contribution(dx,dy,weight,eligible[here[good]])")
    observations, receiving = [], []
    def contribution(dx,dy,weight,positions):
        if receiving:
            receiving[-1].append((dx,dy,weight,positions))
    module = dict(__name__="observed_cross", contribution=contribution)
    exec(compile(source,str(cross_code),"exec"),module)
    def capture(*args):
        buf = []
        receiving.append(buf)
        try:
            values, weights = module["cross"](*args)
        finally:
            receiving.pop()
        return values, weights, buf
    def observe(pair, threshold, common, geometry, offsets, corner, values, np, blurred):
        if not observations:
            shot, unit = expected(np,np.array([[0,1],[0,2]]),np.array([[.5,-.5],[.5,-.5]]),
                                  np.ones((2,2))*4)
            require(abs(shot-.5)<1e-12 and abs(unit-.125)<1e-12, "shared-pixel variance fixture")
        step_values = {}
        for step, points in corner.items():
            before, after = [transfer(np,g,offsets,points,common,b[step])
                             for g,b in zip(geometry,blurred,strict=True)]
            step_values[str(step)] = dict(predictedShotDifferenceDn2=after[0]-before[0],
                                         extraUnitVarianceCoefficient=after[1]-before[1])
        predicted = step_values["2"]["predictedShotDifferenceDn2"] - step_values["1"]["predictedShotDifferenceDn2"]
        coeff = step_values["2"]["extraUnitVarianceCoefficient"] - step_values["1"]["extraUnitVarianceCoefficient"]
        observed = values["convolved_secondMoment"]["contrastDn2"]
        observations.append(dict(group=pair["group"], baseline=pair["baseline"], comparison=pair["comparison"],
                                 year=pair["year"], threshold=threshold, nCommon=int(common.sum()),
                                 observedDn2=observed, shotModelDn2=predicted,
                                 residualDn2=observed-predicted,
                                 residualWithExtraFourDn2=observed-predicted-4*coeff,
                                 byStep=step_values))
    f = previous / "misura.py"
    parent = pinned(f,config["parentCodeSha256"]).decode()
    parent = replace_once(parent, "        native, blurred, mass = [], [], []",
                                    "        native, blurred, mass = [], [], []\n        geometry = []")
    parent = replace_once(parent, "            smoothed, weights = cross(*images, coords, kernel[0], lib)",
        "            smoothed, weights, trace = capture(*images, coords, kernel[0], lib)\n"
        "            geometry.append((trace,weights.reshape(len(offsets),len(sky)),cx,cy,"
        "science[0],float(science[1]['GAIN'])))")
    parent = replace_once(parent, '                row["values"] = values',
        '                row["values"] = values\n'
        '                observe(pair,threshold,common,geometry,offsets,corner,values,np,blurred)')
    scope = dict(__name__="observed_parent", capture=capture, observe=observe)
    exec(compile(parent,str(f),"exec"),scope)
    replay = root / (output.stem + "-replay.json")
    scope["main"](previous,data,model,cross,cross_local,reference,noise,local,replay)
    require(replay.read_bytes() == parent_report, "exact observation replay")
    from statistics import median
    summaries = {}
    for threshold in (.90,.95):
        groups = {}
        for group in ("lunar","control"):
            rows = [r for r in observations if r["threshold"] == threshold and r["group"] == group]
            required = json.loads(parent_report)["summaries"][str(threshold)][group]["eligible"]
            require(len(rows) == required, "coverage")
            groups[group] = dict(eligible=len(rows))
            for key in ("observedDn2","shotModelDn2","residualDn2","residualWithExtraFourDn2"):
                values = [r[key] for r in rows]
                groups[group][key] = dict(median=median(values),positive=sum(x>0 for x in values))
        summaries[str(threshold)] = groups
    record = dict(schema="BKL046_M20_PROPAGATED_SHOT_NOISE_RESULT_V1", exactReplay=True,
                  protocolSha256=hashlib.sha256(raw).hexdigest(), summaries=summaries, pairs=observations,
                  nativeExecutions=0, scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(record,file,sort_keys=True,indent=2,allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main(*(Path(x).resolve() for x in sys.argv[1:]))