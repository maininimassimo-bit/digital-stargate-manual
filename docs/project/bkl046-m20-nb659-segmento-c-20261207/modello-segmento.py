"""Propagate the published segment C profile through the frozen VPHAS+ model."""
from hashlib import sha256
import json
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
DRIVER = "BKL046-M20-VPHAS-Risposta-Halpha-20261207/modello.py"
PRIOR = "BKL046-M20-VPHAS-Risposta-Halpha-20261207/riscontro.json"
PINS = {
    DRIVER: "cfc44bc5e1e1868ea6069f8c79b8bc22976174948c8edf03d930e3b2799f803c",
    PRIOR: "5600828ab112559a1a7b9fbaca65315dade03db8aaca424f45a9257341406f82",
    "segmenti.json": "893d5e55c3f32eee9e3c496f2adc720ac869db6c3fcdce87a78eec810d82eb65",
}


def pinned(base,name):
    raw=(base/name).read_bytes()
    if sha256(raw).hexdigest()!=PINS[name]:
        raise ValueError("SOURCE:"+name)
    return raw


def main(root,runtime):
    digitized=json.loads(pinned(HERE,"segmenti.json"))
    previous=json.loads(pinned(root,PRIOR))
    driver=root/DRIVER
    source=pinned(root,DRIVER).decode("utf-8-sig")
    scope=dict(__name__="m20_vphas_segment_c",__file__=str(driver))
    exec(compile(source,str(driver),"exec"),scope)
    if scope["main"](runtime)!=previous:
        raise ValueError("AVERAGE_CURVE_REPLAY")

    def extent(items):
        return [min(items),max(items)]

    def stats(record):
        rows=record["rows"]
        nominal=next(x for x in rows if x["mode"]=="photonBoth" and all(x[key]==0 for key in
            ("narrowBandShiftAngstrom","slopeF_lambda","velocityKmS","nii6583ToHalpha")))
        return dict(nominal=nominal,
                    continuumMatchedLineFraction=extent([x["fractionLineRemovedByContinuumMatchedScaling"] for x in rows]),
                    empiricalLineFraction=extent([t for x in rows for t in x["fractionsLineRemovedByObservedSlopes"]]),
                    rPerNbLineAdu=extent([q/s for x in rows for q,s in zip(x["fractionsLineRemovedByObservedSlopes"],
                                                                            record["observedSlopes"],strict=True)]))

    def apply(segment, shifts):
        def profile(np):
            x,y=np.asarray(digitized["curves"][segment]["points"],dtype=float).T
            return (x,y),dict(source="Drew et al. 2014 figure 9",segment=segment)
        hook='    ha, ha_params = profile("Halpha", 0)'
        shifts_hook='(-10,0,10), (-2,0,2)'
        if source.count(hook)!=1 or source.count(shifts_hook)!=1:
            raise ValueError("MODEL_HOOK")
        instrument=dict(__name__="m20_vphas_published_profile",__file__=str(driver),
                        published_profile=profile,published_shifts=shifts)
        adjusted=source.replace(hook,'    ha, ha_params = published_profile(np)')
        adjusted=adjusted.replace(shifts_hook,'published_shifts, (-2,0,2)')
        exec(compile(adjusted,str(driver),"exec"),instrument)
        return instrument["main"](runtime)

    c=digitized["segmentCCentralWavelengthAngstrom"]
    offsets=(round(c["center"]-c["mean"],1),0,round(c["corner"]-c["mean"],1))
    mean=apply("mean",(-10,0,10))
    segment=apply("C",offsets)
    if digitized["mapping"]["segment"]!="C" or len(segment["rows"])!=162:
        raise ValueError("SEGMENT_MODEL_ROSTER")
    return dict(schema="BKL046_M20_VPHAS_SEGMENT_C_LEAKAGE_V1",pins=PINS,
                mapping=digitized["mapping"],segmentMeanProfileDerivedFromFigure=True,
                labCentralWavelengthsAngstrom=c,modeledOffsetsAngstrom=offsets,
                summaries=dict(svoAverage=stats(previous),publishedAverage=stats(mean),publishedSegmentC=stats(segment)),
                segmentRows=segment["rows"], localExposureThroughputMeasured=False,
                scientificClosures=0,nativeExecutions=0)


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1]),Path(sys.argv[2])),sort_keys=True,indent=2,allow_nan=False))
