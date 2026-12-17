"""Summarize paired training-set diagnostics by pose, retaining the underlying reports."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).parent
ROOT = HERE.parent
M42 = ROOT/"BKL046-CFA-M42-Square-registrazione-disgiunta-20261206/riscontro.json"
IC = ROOT/"BKL046-CFA-IC1805-Square-registrazione-disgiunta-20261206/riscontro-centroidi-verificato.json"
PREVIOUS = {
    M42: "062338dea9857c795820cf924a5f03ba2731957cbae9911d1878b8d7020433a4",
    IC: "9826e5b3cbd0e87d83e35e570a4c413878c191d0a78c5f5e5bd92ac308aa9e76",
}


def pinned(path):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != PREVIOUS[path]:
        raise ValueError(f"{path.name}: fingerprint differs")
    return json.loads(raw)


def interval(v):
    return [min(v),max(v)]


def summarize(rows):
    models = ("translation","similarity","affine")
    medians = {m:[r["heldResidual"][m]["median"] for r in rows] for m in models}
    half = [h for r in rows for h in r["spatialHalfTraining"].values()]
    accepted = [h for h in half if "displacementFromFull" in h]
    return {
        "poses": len(rows),
        "heldSourcePoseAssociations":sum(r["heldCount"] for r in rows),
        "trainingStarsPerPoseRange":interval([r["trainingCount"] for r in rows]),
        "heldMedianResidualNativePixelRangeAcrossPoses":{m:interval(v) for m,v in medians.items()},
        "affineBetterMedianThanSimilarityPoses":sum(a<s for a,s in zip(medians["affine"],medians["similarity"],strict=True)),
        "affineBetterMedianThanTranslationPoses":sum(a<t for a,t in zip(medians["affine"],medians["translation"],strict=True)),
        "largestSingleTrainingStarOmissionShiftNativePixels":max(r["leaveOneTrainingStarMaxDisplacement"]["max"] for r in rows),
        "spatialHalfFitsAccepted":len(accepted),"spatialHalfFitsExcluded":len(half)-len(accepted),
        "largestSpatialHalfSelectionShiftNativePixels":max(h["displacementFromFull"]["max"] for h in accepted),
    }


def main(out):
    m42_raw, ic_raw = (HERE/name for name in ("m42.json","ic1805.json"))
    m42, ic1805 = (json.loads(path.read_bytes()) for path in (m42_raw,ic_raw))
    m42_prior, ic_prior = (pinned(path) for path in (M42,IC))
    cases = m42["frames"]
    for row, prior in zip(cases,m42_prior["registration"][1:],strict=True):
        assert row["frame"]==prior["name"]
        assert abs(row["heldResidual"]["affine"]["median"]-prior["medianHeldPixelResidual"])<1e-10
    ic_cases = []
    for row, prior in zip(ic1805["registration"],ic_prior["registration"],strict=True):
        assert {k:v for k,v in row.items() if k != "trainingSensitivity"}==prior
        if "trainingSensitivity" in row:
            ic_cases.append(row["trainingSensitivity"])
    assert ic1805["results"]==ic_prior["results"] and len(ic_cases)==10 and len(cases)==15
    report = {
        "schema":"BKL046_CFA_REGISTRATION_TRAINING_STABILITY_V1",
        "reportsSha256":{path.name:sha256(path.read_bytes()).hexdigest() for path in (m42_raw,ic_raw)},
        "m42":summarize(cases), "ic1805":summarize(ic_cases),
        "ic1805AttemptedPoses":ic1805["attemptedFrames"],"ic1805PreviousPhotometryExactlyReproduced":True,
        "scope":"Real centroids. Held stars never fit. Spatial halves retain held cohort and can extrapolate.",
        "independentAbsoluteAstrometricReference":False,"pixInsightStarted":False,"scientificClosure":False,
    }
    with out.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(Path(sys.argv[1]))
