"""Measure raw amplifier headroom for the stellar transfer of SMP31 flux."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from astropy.io import fits
import numpy as np

ROOT=Path(__file__).parent.parent
RAW=ROOT/"BKL046-DeMCELS-SMP31-segnale-raw-20261206"
REC=ROOT/"BKL046-DeMCELS-SMP31-recupero-reale-controllo-590s-20261206/verifica.py"
REC_SHA="619e86929c7d6b487ecbb646e101954207f4de3ed7b55790a677ec71adc3bd9c"
RAW_CODE_SHA="612aadb32fc2063af81034f127f64c134afa846c73c33b03f2ca0d457f8858b0"
SELECT_SHA="7d4348c101f97509290ce67984aa2aca4cdf14bcb1a0717cdb95ef26e5f2af0b"
EQUALITY_SHA="901b5ad039403e2b007e2178cd0014187c5fa1d5eee9c2382a5ffc63698384e6"


def blob(path,expected):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=expected:
        raise ValueError(f"{path.name}: fingerprint differs")
    return data


def program(path,pin):
    context={"__name__":"fixed_source","__file__":str(path)}
    exec(compile(blob(path,pin),str(path),"exec"),context)
    return context


def sample(frame,pos,hdr,ccd,raw,helper):
    data,dq,wcs,_=frame
    x,y=map(float,wcs.world_to_pixel(pos))
    xx,yy=np.meshgrid(round(x)+np.arange(-6,7),round(y)+np.arange(-6,7))
    if xx.min()<0 or yy.min()<0 or xx.max()>=data.shape[1] or yy.max()>=data.shape[0]:
        raise ValueError("Source too close to CCD edge")
    radial=pos.separation(wcs.pixel_to_world(xx,yy)).arcsec
    selected=radial<=1.
    xy=[xx[selected]+2,yy[selected]+2]
    section,mapping,inside=(helper[k] for k in ("section","map_section","inside"))
    detector=section(raw.header["DETSEC"])
    physical=mapping(xy,ccd,detector)
    if not np.all(inside(physical,section(hdr["DETSEC"]))):
        raise ValueError("Aperture outside calibrated detector section")
    native=mapping(physical,detector,section(raw.header["DATASEC"]))
    amps=[a for a in "AB" if np.all(inside(native,section(raw.header["DATASEC"+a])))]
    if len(amps)!=1:
        raise ValueError("Aperture spans amplifier sections")
    xraw,yraw=native-1
    if xraw.min()<0 or yraw.min()<0 or xraw.max()>=raw.data.shape[1] or yraw.max()>=raw.data.shape[0]:
        raise ValueError("Aperture outside raw array")
    amp=amps[0]
    signal=raw.data[yraw,xraw]
    dq_peak=dq[yy[selected],xx[selected]]
    peak=float(signal.max())
    threshold=float(raw.header["SATURAT"+amp])
    return {"amplifier":amp,"thresholdADU":threshold,"rawPeakADU":peak,
            "rawPeakFractionOfThreshold":peak/threshold,
            "pixelCountAtOrAboveThreshold":int(np.count_nonzero(signal>=threshold)),
            "dirtyDQInPeakAperture":int(np.count_nonzero(dq_peak))}


def run():
    common=program(REC,REC_SHA)
    helper=program(RAW/"misura.py",RAW_CODE_SHA)
    read,program2=(common[k] for k in ("read","program"))
    photo=program2("photometry")
    selection=program2("calibrationCode")["candidates"](read("catalog")[1])
    cal=json.loads(read("calibration")[1])
    train,held=set(cal["trainingSourceIds"]),set(cal["holdoutSourceIds"])
    assert {name for name,_ in selection}==train|held
    rows={r["measurement"]["exposureNumber"]:r for r in json.loads(read("detectors")[1])["observations"]}
    extracts={r["exposure"]:r for r in json.loads(blob(RAW/"raw-detectors.json",SELECT_SHA))["exposures"]}
    validated={r["exposure"]:r for r in json.loads(blob(RAW/"confronto.json",EQUALITY_SHA))["observed"]}
    observations={}
    for exp in (809831,809856):
        row=rows[exp]
        r=extracts[exp]
        assert validated[exp]["selectionSha256"]==r["sha256"] and validated[exp]["pixelsIdentical"]==8955360
        frame=photo["prepare"](common["DETECTORS"],row)
        sci=row["scienceDetector"]
        with fits.open(common["DETECTORS"]/sci["name"],memmap=False) as stack, fits.open(RAW/r["file"],memmap=False) as raw:
            blob(RAW/r["file"],r["sha256"])
            assert raw[0].header["EXPNUM"]==stack[0].header["EXPNUM"]==exp
            hdr=stack[1].header
            assert (hdr["CCDNUM"],raw[1].header["CCDNUM"])==(25,25)
            assert all(hdr[k]==v for k,v in (("LTM1_1",1),("LTM2_2",1),("LTV1",-1),("LTV2",-1)))
            ccd=helper["section"](stack[0].header["CCDSEC"])
            assert tuple(abs(a-b)-1 for a,b in ccd)==frame[0].shape[::-1]
            stars={}
            for name,pos in selection:
                try:
                    phot,=photo["measure"](frame,pos,(2.5,))
                    raw_sample=sample(frame,pos,hdr,ccd,raw[1],helper)
                    if not phot["eligibleForPhotometricComparison"]:
                        raise ValueError("Insufficient DQ-zero support or aperture signal")
                    if raw_sample["dirtyDQInPeakAperture"] or raw_sample["pixelCountAtOrAboveThreshold"]:
                        raise ValueError("Peak aperture contains bad or clipped pixels")
                    stars[name]=raw_sample|{"netFluxPerSecond":phot["netFluxPerSecond"]}
                except ValueError as exc:
                    stars[name]={"reject":str(exc)}
        observations[exp]=stars
    short,long=(observations[e] for e in (809831,809856))
    result=[]
    for name,p in selection:
        a,b=short[name],long[name]
        entry={"sourceId":name,"cohort":"training" if name in train else "held","short":a,"long":b}
        if "reject" in a or "reject" in b:
            result.append(entry|{"reject":"Aperture not accepted in both exposures"})
        else:
            result.append(entry|{"relativeFluxPerSecond":b["netFluxPerSecond"]/a["netFluxPerSecond"],
                                 "sameAmplifier":a["amplifier"]==b["amplifier"]})
    same=[r for r in result if r.get("sameAmplifier")]
    assert len(same)>=3
    for amp in ("A","B"):
        eligible=[r for r in same if r["long"]["amplifier"]==amp]
        baseline=[r["relativeFluxPerSecond"] for r in eligible if r["cohort"]=="training"]
        if len(baseline)>=3:
            scale=float(np.median(baseline))
            for r in eligible:
                r["relativeToTrainingAmplifierScale"]=r["relativeFluxPerSecond"]/scale-1
    return {"schema":"BKL046_SMP31_590S_STELLAR_RAW_HEADROOM_V1","sourceParentEquivalenceSha256":EQUALITY_SHA,
            "selectedDetectorManifestSha256":SELECT_SHA,"relativeToExposure":809831,"longExposure":809856,
            "nativeSamplesMeasureRawHeaderThresholdFraction":True,"absoluteLinearityQualified":False,
            "coadCalibrationChanged":False,"scientificClosure":False,"stars":result}


if __name__=="__main__":
    with Path(sys.argv[1]).open("x", encoding="utf-8",newline="\n") as out:
        json.dump(run(),out,indent=2,allow_nan=False)
        out.write("\n")
