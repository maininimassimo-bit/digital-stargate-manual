"""Propagate measured disjoint-star M42 registration residuals into the paired Square flux test."""
from hashlib import sha256
from pathlib import Path
import runpy

ROOT = Path(__file__).parent.parent
SOURCE = ROOT/"BKL046-CFA-M42-Square-flusso-appaiato-20261205/verifica.py"
PIN = "4e2327d3037e59dcad5c110547b3421afc7746e375853a21c3a17aac4f228f56"


def positions_for(np, coords, reference, held):
    trained = ~held
    if trained.sum()!=20 or held.sum()!=24:
        raise ValueError("Frozen disjoint training cohort differs")
    center = reference[trained].mean(axis=0)
    span = reference[trained].std(axis=0)
    if np.any(span <= 0):
        raise ValueError("Degenerate reference positions")
    design = np.column_stack((np.ones(len(reference)),(reference-center)/span))
    coefficients, _, rank, singular = np.linalg.lstsq(design[trained], coords[trained], rcond=None)
    if rank != 3 or singular[0]/singular[-1] > 50:
        raise ValueError("Affine stellar fit not supported")
    predict = design @ coefficients
    distances = np.linalg.norm(predict-coords,axis=1)
    return predict, {"trainingNativePixelResidual":distances[trained].tolist(),
                     "heldNativePixelResidual":distances[held].tolist(),
                     "medianHeldPixelResidual":float(np.median(distances[held])),
                     "maximumHeldPixelResidual":float(np.max(distances[held]))}


def quantify(np, totals, aperture, sky, held, ids):
    compared={}
    for i,channel in enumerate("RGB"):
        shared=np.logical_and.reduce([pair[1][:,i]>1e-14 for pair in totals.values()])
        rows=[]
        for j in np.flatnonzero(held):
            group={"sourceId":ids[j]}
            crop,bg=shared[j]&aperture,shared[j]&sky
            if crop.sum()<.98*aperture.sum() or bg.sum()<.98*sky.sum():
                rows.append(group|{"exclusion":"Common aperture or sky support below 98%"})
                continue
            values={}
            for key,(flux,weight) in totals.items():
                sample=flux[j,i,crop]/weight[j,i,crop]
                background=np.median(flux[j,i,bg]/weight[j,i,bg])
                values[key]=float((sample-background).sum()*.25)
            if any(not np.isfinite(v) or v<=0 for v in values.values()):
                rows.append(group|{"exclusion":"Nonpositive or nonfinite matched flux"})
                continue
            measured=100*(values[.7,"centroid"]/values[1.,"centroid"]-1)
            predicted=100*(values[.7,"affine"]/values[1.,"affine"]-1)
            rows.append(group|{"pairedSamples":int(crop.sum()),"measuredPercent":measured,
                              "affinePercent":predicted,"changePercentagePoints":predicted-measured})
        valid=[x for x in rows if "exclusion" not in x]
        a=np.array([r["measuredPercent"] for r in valid])
        b=np.array([r["affinePercent"] for r in valid])
        if not len(a):
            raise ValueError("No matched held-out measurements")
        compared[channel]={"compared":len(valid),"excluded":len(rows)-len(valid),
                           "measuredMedianAbsolutePercent":float(np.median(np.abs(a))),
                           "affineMedianAbsolutePercent":float(np.median(np.abs(b))),
                           "measuredMaxAbsolutePercent":float(np.max(np.abs(a))),
                           "affineMaxAbsolutePercent":float(np.max(np.abs(b))),
                           "medianAbsoluteChangePercentagePoints":float(np.median(np.abs(b-a))),
                           "maxAbsoluteChangePercentagePoints":float(np.max(np.abs(b-a))),
                           "signFlips":int(np.count_nonzero(a*b<0)),"sources":rows}
    return compared


def main():
    raw=SOURCE.read_bytes()
    if sha256(raw).hexdigest()!=PIN:
        raise ValueError("Pinned M42 base program differs")
    text=raw.decode("utf-8").replace("\r\n","\n")
    transformations=(
        ("    totals={k:[np.zeros((44,3,len(x))),np.zeros((44,3,len(x)))] for k in (.7,1.0)}",
         """    totals={(width,mode):[np.zeros((44,3,len(x))),np.zeros((44,3,len(x)))]
            for width in (.7,1.0) for mode in ("centroid","affine")}
    reference = None
    registration = []"""),
        ("        coordinates=2*np.asarray([positions[sid] for sid in ids])+.5",
         """        coordinates=2*np.asarray([positions[sid] for sid in ids])+.5
        if reference is None:
            reference=coordinates.copy()
        predicted, offsets=positions_for(np,coordinates,reference,held)
        registration.append({"name":frame["name"],**offsets})"""),
        ("                for width,(flux,weight) in totals.items():\n                    dw,df=accumulate(np,axis,coordinates[sl]",
         """                for (width,mode),(flux,weight) in totals.items():
                    centers=coordinates if mode=="centroid" else predicted
                    dw,df=accumulate(np,axis,centers[sl]"""),
        ("result=quantify(np,totals[.7],totals[1.0],aperture,sky,held)",
         "result=compare(np,totals,aperture,sky,held,ids)"),
        ("BKL046_M42_SQUARE_PAIRED_APERTURE_FLUX_V1","BKL046_M42_SQUARE_HELD_AFFINE_SENSITIVITY_V1"),
        ('estimate="100 * (pixfrac 0.7 / pixfrac 1.0 - 1); fixed same output support",',
         """estimate="100 * (pixfrac 0.7 / pixfrac 1.0 - 1) across common support of all four configurations",
                registration=registration, registeredUsing20DisjointSources=True,
                referenceUsesMeasuredPositionsOnOnePose=True, baseCodeSha256=SOURCE_PIN,"""),
    )
    for before,after in transformations:
        if text.count(before)!=1:
            raise ValueError("Targeted base program text differs")
        text=text.replace(before,after)
    scope={"__file__":str(SOURCE),"__name__":"fixed_square_method",
           "positions_for":positions_for,"compare":quantify,"SOURCE_PIN":PIN}
    exec(compile(text,str(SOURCE),"exec"),scope)
    scope["main"]()


if __name__=="__main__":
    main()