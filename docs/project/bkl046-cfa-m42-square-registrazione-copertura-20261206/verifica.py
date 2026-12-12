"""Propagate spatially limited stellar registration to M42 paired Square photometry."""
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).parent.parent
SOURCE = ROOT/"BKL046-CFA-M42-Square-flusso-appaiato-20261205/verifica.py"
SOURCE_SHA = "4e2327d3037e59dcad5c110547b3421afc7746e375853a21c3a17aac4f228f56"
GEOMETRY = ROOT/"BKL046-CFA-stabilita-stelle-registrazione-20261206/verifica.py"
GEOMETRY_SHA = "bf17ece52a74b80525d343fd3b4fc209c3547cdf382e009dbc1dc351790fd5ea"
MODES = ("centroid","affine","lowX","highX")


def raw_text(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"{path.name}: pinned program differs")
    return raw.decode("utf-8").replace("\r\n","\n")


def fit_centers(np, reference, observed, held, affine):
    training = np.flatnonzero(~held)
    assert len(training)==20 and int(held.sum())==24
    x_order = training[np.lexsort((training,reference[training,0]))]
    indices = {"affine":training,"lowX":x_order[:10],"highX":x_order[10:]}
    predictions = {"centroid":observed}
    for mode, group in indices.items():
        predictions[mode] = affine(np,reference[group],observed[group],reference)
    geometry = {}
    for mode, prediction in predictions.items():
        distances = np.linalg.norm(prediction[held]-predictions["affine"][held],axis=1)
        geometry[mode] = {"medianShiftFromFullAffine":float(np.median(distances)),
                          "maxShiftFromFullAffine":float(np.max(distances))}
    return predictions, geometry


def measure(np, groups, aperture, sky, held, ids):
    results = {}
    for i,channel in enumerate("RGB"):
        shared = np.logical_and.reduce([pair[1][:,i]>1e-14 for pair in groups.values()])
        rows = []
        for j in np.flatnonzero(held):
            crop,bg = shared[j]&aperture,shared[j]&sky
            row = {"sourceId":ids[j],"apertureSamples":int(crop.sum()),"skySamples":int(bg.sum())}
            if crop.sum()<.98*aperture.sum() or bg.sum()<.98*sky.sum():
                rows.append(row|{"exclusion":"Common aperture or sky support below 98%"})
                continue
            values = {}
            for key,(flux,weight) in groups.items():
                sample = flux[j,i,crop]/weight[j,i,crop]
                background = np.median(flux[j,i,bg]/weight[j,i,bg])
                values[key] = float((sample-background).sum()*.25)
            if any(not np.isfinite(x) or x<=0 for x in values.values()):
                rows.append(row|{"exclusion":"Matched aperture flux nonpositive or nonfinite"})
                continue
            rows.append(row|{"pixfracPercentByRegistration":{
                mode:100*(values[.7,mode]/values[1.,mode]-1) for mode in MODES}})
        passed = [r["pixfracPercentByRegistration"] for r in rows if "exclusion" not in r]
        if not passed:
            raise ValueError(f"No supported measured sources in {channel}")
        full = np.asarray([r["affine"] for r in passed])
        sensitivity={}
        for mode in MODES:
            values = np.asarray([r[mode] for r in passed])
            delta = values-full
            sensitivity[mode] = {
                "medianAbsolutePixfracPercent":float(np.median(np.abs(values))),
                "maximumAbsolutePixfracPercent":float(np.max(np.abs(values))),
                "medianAbsoluteChangeFromFullAffinePercentagePoints":float(np.median(np.abs(delta))),
                "maximumAbsoluteChangeFromFullAffinePercentagePoints":float(np.max(np.abs(delta))),
                "signFlipsFromFullAffine":int(np.count_nonzero(values*full<0)),
            }
        results[channel] = {"compared":len(passed),"excluded":len(rows)-len(passed),
                            "sensitivity":sensitivity,"sources":rows}
    return results


def main():
    source = raw_text(SOURCE,SOURCE_SHA)
    geometry = {"__file__":str(GEOMETRY),"__name__":"fixed_registration_geometry"}
    exec(compile(raw_text(GEOMETRY,GEOMETRY_SHA),str(GEOMETRY),"exec"),geometry)
    replacements = (
        ("    totals={k:[np.zeros((44,3,len(x))),np.zeros((44,3,len(x)))] for k in (.7,1.0)}",
         """    totals={(width,mode):[np.zeros((44,3,len(x))),np.zeros((44,3,len(x)))]
            for width in (.7,1.0) for mode in MODES}
    reference = None
    registration = []"""),
        ("        coordinates=2*np.asarray([positions[sid] for sid in ids])+.5",
         """        coordinates=2*np.asarray([positions[sid] for sid in ids])+.5
        if reference is None:
            reference=coordinates.copy()
        models, shifts=fit_centers(np,reference,coordinates,held,affine)
        registration.append({"name":frame["name"],"heldShiftFromFullAffine":shifts})"""),
        ("                for width,(flux,weight) in totals.items():\n                    dw,df=accumulate(np,axis,coordinates[sl]",
         """                for (width,mode),(flux,weight) in totals.items():
                    dw,df=accumulate(np,axis,models[mode][sl]"""),
        ("result=quantify(np,totals[.7],totals[1.0],aperture,sky,held)",
         "result=measure_coverage(np,totals,aperture,sky,held,ids)"),
        ("BKL046_M42_SQUARE_PAIRED_APERTURE_FLUX_V1","BKL046_M42_SQUARE_SPATIAL_REGISTRATION_COVERAGE_V1"),
        ('estimate="100 * (pixfrac 0.7 / pixfrac 1.0 - 1); fixed same output support",',
         """estimate="100 * (pixfrac 0.7 / pixfrac 1.0 - 1) on the support common to all eight configurations",
                registration=registration, trainingStarsPerHalf=10, calibrationStarOrder="Reference x then frozen ordinal",
                referenceUsesMeasuredPositionsOnOnePose=True, baseCodeSha256=SOURCE_PIN,
                registrationCodeSha256=GEOMETRY_PIN, independentAbsolutePhotometry=False,"""),
    )
    for before,after in replacements:
        if source.count(before)!=1:
            raise ValueError("Pinned M42 integration anchor differs")
        source=source.replace(before,after)
    scope={"__file__":str(SOURCE),"__name__":"fixed_m42_flux","MODES":MODES,"affine":geometry["affine"],
           "fit_centers":fit_centers,"measure_coverage":measure,"SOURCE_PIN":SOURCE_SHA,"GEOMETRY_PIN":GEOMETRY_SHA}
    exec(compile(source,str(SOURCE),"exec"),scope)
    scope["main"]()


if __name__=="__main__":
    main()
