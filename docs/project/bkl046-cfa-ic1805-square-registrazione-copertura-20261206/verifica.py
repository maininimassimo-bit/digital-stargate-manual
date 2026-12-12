"""Propagate actual IC 1805 centroid coverage into paired Square photometry."""
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).parent.parent
IC = ROOT/"BKL046-CFA-IC1805-Square-registrazione-disgiunta-20261206/verifica-centroidi.py"
IC_SHA = "fe180ee01db05023bb20c4b9e1c4fc04b345db9c9562a6923a3b95e74bb28d4d"
M42 = ROOT/"BKL046-CFA-M42-Square-registrazione-copertura-20261206/verifica.py"
M42_SHA = "baaae26d5c4367622c6118fe505c0c43e0057757350ca8d5243433d833678130"
GEOMETRY = ROOT/"BKL046-CFA-stabilita-stelle-registrazione-20261206/verifica.py"
GEOMETRY_SHA = "bf17ece52a74b80525d343fd3b4fc209c3547cdf382e009dbc1dc351790fd5ea"


def pinned(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"{path.name}: fingerprint differs")
    return raw.decode("utf-8").replace("\r\n","\n")


def replace(text, old, updated):
    if text.count(old)!=1:
        raise ValueError(f"Pinned integration anchor differs: {old[:80]}")
    return text.replace(old,updated)


def main():
    m42 = pinned(M42,M42_SHA)
    m42 = replace(
        m42,
        '''        if not passed:
            raise ValueError(f"No supported measured sources in {channel}")''',
        '''        if not passed:
            results[channel] = {"compared":0,"excluded":len(rows),"sensitivity":None,"sources":rows}
            continue''')
    methods = {"__file__":str(M42),"__name__":"fixed_coverage_photometry"}
    exec(compile(m42,str(M42),"exec"),methods)
    geometry = {"__file__":str(GEOMETRY),"__name__":"fixed_coverage_geometry"}
    exec(compile(pinned(GEOMETRY,GEOMETRY_SHA),str(GEOMETRY),"exec"),geometry)
    affine = geometry["affine"]

    def positions(np, reference, offsets, training, held):
        observed = reference.copy()
        for idx, delta in offsets.items():
            observed[idx] += delta
        measured,full,stable = fit_original(np,reference,offsets,training,held)
        training = np.asarray(training)
        x_order = training[np.lexsort((training, reference[training,0]))]
        low,high = np.array_split(x_order,2)
        predictions = {"centroid":measured,"affine":full}
        for name, group in (("lowX",low),("highX",high)):
            predictions[name] = affine(np,reference[group],observed[group],reference[held])
        stable["trainingStarsPerHalf"] = [len(low),len(high)]
        stable["maximumHalfShiftFromFullAffine"] = {
            key:float(np.linalg.norm(predictions[key]-full,axis=1).max()) for key in ("lowX","highX")
        }
        return measured,predictions,stable

    ic = pinned(IC,IC_SHA)
    for old,new in (
        ('comparator=runpy.run_path(str(M42))["quantify"]','comparator=coverage_measure'),
        ('for width in (.7,1.0) for kind in ("centroid","affine")','for width in (.7,1.0) for kind in COVERAGE_MODES'),
        ('coords=(centered if kind=="centroid" else predicted)[sl]','coords=predicted[kind][sl]'),
        ('BKL046_IC1805_SQUARE_MEASURED_CENTROIDS_V2','BKL046_IC1805_SQUARE_SPATIAL_REGISTRATION_COVERAGE_V1'),
        ('"baseMethodSha256":BASE_SHA,"comparisonMethodSha256":COMPARATOR_SHA,',
         '"baseMethodSha256":BASE_SHA,"comparisonMethodSha256":COMPARATOR_SHA,\n'
         '              "coverageMeasurementSha256":COVERAGE_PIN,"coverageGeometrySha256":GEOMETRY_PIN,'
         '"trainingOrdering":"Reference x then frozen ordinal",'),
        ('"fit_registration":fit,"measure_green":green_offsets,',
         '"fit_registration":coverage_positions,"measure_green":green_offsets,"COVERAGE_MODES":COVERAGE_MODES,'
         '"COVERAGE_PIN":COVERAGE_PIN,"GEOMETRY_PIN":GEOMETRY_PIN,'),
    ):
        ic = replace(ic,old,new)
    scope = {
        "__file__":str(IC),"__name__":"fixed_ic1805_source","coverage_measure":methods["measure"],
        "coverage_positions":positions,"COVERAGE_MODES":methods["MODES"],
        "COVERAGE_PIN":M42_SHA,"GEOMETRY_PIN":GEOMETRY_SHA,
    }
    exec(compile(ic,str(IC),"exec"),scope)
    fit_original = scope["fit"]
    scope["main"]()


if __name__=="__main__":
    main()
