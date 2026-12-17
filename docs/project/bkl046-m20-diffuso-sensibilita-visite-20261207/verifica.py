"""Audit the robustness of the 250-pixel M20 diffuse coverage threshold."""

from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import sys


DRIVER = "BKL046-M20-ZTF-VPHAS-Confronto-Diffuso-20261207/confronta.py"
PARENT = "BKL046-M20-ZTF-VPHAS-Confronto-Diffuso-20261207/riscontro.json"
PINS = {
    DRIVER: "97624863616ff82c8d1a677d89b4988751eeddee766306635b86dad6520b7a05",
    PARENT: "2cacc099c2166ff09e66f4514824aee4726dfc3d01a732ce28c20cee5f9a1475",
}
MIN_PIXELS = 250


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def pinned(root, name):
    data = (root/name).read_bytes()
    need(sha256(data).hexdigest() == PINS[name], name)
    return data


def sensitivity(evaluate, np, xs, ys, kept, slot, shassa, bands, flux, grey, base, ids):
    present = np.isfinite(flux)
    count = present.sum(axis=0)
    epoch18 = np.array([label.startswith("2018") for label in ids])
    epoch19 = np.array([label.startswith("2019") for label in ids])
    need(len(ids)==18 and epoch18.sum()==8 and epoch19.sum()==10, "VISIT_ROSTER")
    results = {}

    def support(mask):
        selected = base & mask
        survive = selected[kept].sum(axis=1)>=20
        cells = kept[survive]
        compact, coarse = np.unique(slot[survive],return_inverse=True)
        blank = np.zeros_like(base)
        blank[cells] = selected[cells]
        return cells, compact, coarse, blank

    def coverage(cells, compact, selected):
        return dict(cells=len(cells), shassaPixels=len(compact), samples=int(selected.sum()),
                    meetsFrozenThreshold=len(compact)>=MIN_PIXELS)

    def summarized(result):
        output = {}
        for mode, value in result.items():
            model = value["models"]["planeAndRI"]
            output[mode] = dict(heldNbSse=model["heldNbSse"],
                rankNbZtf=model["rank"]["NB659/ZTF-r"]["all"],
                rankZtfShassa=model["rank"]["ZTF-r/SHASSA"]["all"],
                heldMedianVisitRangeDn=[fold["heldMedianVisitRangeDn"] for fold in value["folds"]])
        return output

    for j, omitted in enumerate(ids):
        cells, compact, coarse, selected = support(count-present[j]>=2)
        row = coverage(cells,compact,selected)
        need(len(compact)<=len(shassa), "COVERAGE_INCREASE")
        if row["meetsFrozenThreshold"]:
            keep = np.arange(len(ids))!=j
            args = np,xs,ys,cells,coarse,shassa[compact],bands
            reference = evaluate(*args,flux,grey,selected,ids)
            omitted_result = evaluate(*args,flux[keep],grey[keep],selected,
                                      [label for i,label in enumerate(ids) if keep[i]])
            row.update(allVisitsOnSameSupport=summarized(reference),
                       missingVisitOnSameSupport=summarized(omitted_result))
        results[omitted] = row

    pairs = []
    for a,b in combinations(range(len(ids)),2):
        cells, compact, _, selected = support(count-present[a]-present[b]>=2)
        pairs.append(dict(omitted=[ids[a],ids[b]],**coverage(cells,compact,selected)))

    n18, n19 = present[epoch18].sum(axis=0),present[epoch19].sum(axis=0)
    epochs = {}
    for key, mask in (("2018",n18>=2),("2019",n19>=2),("onePerEpoch",(n18>=1)&(n19>=1))):
        cells, compact, _, selected = support(mask)
        epochs[key] = coverage(cells,compact,selected)
    return dict(byOmittedVisit=results, byOmittedPair=pairs, epochSupport=epochs,
                baseline=dict(shassaPixels=len(shassa),cells=len(kept),samples=int(base.sum())))


def main(root,work,assets,archive):
    source = pinned(root,DRIVER).decode("utf-8-sig")
    previous = json.loads(pinned(root,PARENT))
    hook = "            metrics=evaluate(np,xs,ys,kept,slot,shassa,bands,flux,grey,usable,ids)"
    addition = ("\n            extra.update(sensitivity(evaluate,np,xs,ys,kept,slot,"
                "shassa,bands,flux,grey,usable,ids))")
    need(source.count(hook)==1,"BASELINE_DRIVER_INTERFACE")
    extra = {}
    scope = dict(__name__="m20_leave_visits",extra=extra,sensitivity=sensitivity)
    exec(compile(source.replace(hook,hook+addition),str(root/DRIVER),"exec"),scope)
    actual=scope["main"](root,work,assets,archive)
    need(actual==previous,"BASELINE_DIFFUSE_REPLAY")
    need(len(extra["byOmittedVisit"])==18 and len(extra["byOmittedPair"])==153,
         "SENSITIVITY_ROSTER")
    return dict(schema="BKL046_M20_DIFFUSE_VISIT_OMISSION_V1", pins=PINS, baselineReproduced=True,
                minimumShassaPixels=MIN_PIXELS, minimumVisitsPerSample=2, minimumSamplesPerCell=20,
                angularTargetArcsec=4, result=extra, scientificClosures=0, nativeExecutions=0)


if __name__=="__main__":
    report=main(*(Path(arg) for arg in sys.argv[1:5]))
    with Path(sys.argv[5]).open("x", encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")