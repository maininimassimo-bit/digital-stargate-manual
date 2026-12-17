"""Census near-threshold controls on the raw N6 amplifier containing SMP31."""
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import sys

from astropy.coordinates import SkyCoord
from astropy.io import fits
import numpy as np
from scipy.ndimage import maximum_filter


ROOT=Path(__file__).parent.parent
NATIVE=ROOT/"BKL046-DeMCELS-SMP31-recupero-reale-controllo-590s-20261206"
RECOVERED=ROOT/"BKL046-DeMCELS-SMP31-file-esclusi-20261206"
RAW=ROOT/"BKL046-DeMCELS-SMP31-segnale-raw-N6-20261206"
SECTIONS=ROOT/"BKL046-DeMCELS-SMP31-segnale-raw-20261206/misura.py"
SAMPLE=ROOT/"BKL046-DeMCELS-SMP31-linearita-copertura-stelle-20261206/verifica.py"
PINS={
    "nativeCode":"619e86929c7d6b487ecbb646e101954207f4de3ed7b55790a677ec71adc3bd9c",
    "recovered":"8a23314c35e2e460c89a756b299e559209825d92a2536d677148546a5c785d21",
    "raw":"947ec67b5d589dea0649dbefb08cd7bb65901005cf932975bb8f0aa2d43aa38d",
    "sections":"612aadb32fc2063af81034f127f64c134afa846c73c33b03f2ca0d457f8858b0",
    "sample":"12744ebb724900f57c1f1c3757c163f238a3983c83727f486280da80f4af88f4",
}
TARGET=SkyCoord(77.3342916667,-67.7903333333,unit="deg")
SHORT,LONG=810107,810113
LOWER=.75


def read(path,key):
    val=path.read_bytes()
    if sha256(val).hexdigest()!=PINS[key]:
        raise ValueError(f"{path.name}: fingerprint differs")
    return val


def scoped(path,key):
    ctx={"__name__":"pinned_code","__file__":str(path)}
    exec(compile(read(path,key),str(path),"exec"),ctx)
    return ctx


def run():
    core=scoped(NATIVE/"verifica.py","nativeCode")
    helper=scoped(SECTIONS,"sections")
    aperture_peak=scoped(SAMPLE,"sample")["sample"]
    inst=json.loads(read(RECOVERED/"riscontro.json","recovered"))
    lineage=json.loads(read(RAW/"riscontro.json","raw"))
    reduced={r["measurements"]["exposureNumber"]:r for r in inst["observations"] if r["version"]=="vx"}
    raw={r["exp"]:r for r in lineage["observations"] if r["version"]=="vx"}
    assert reduced.keys()==raw.keys()=={SHORT,LONG}
    photo,psf,cal_code=(core["program"](x) for x in ("photometry","psf","calibrationCode"))
    selection=cal_code["candidates"](core["read"]("catalog")[1])
    cal=json.loads(core["read"]("calibration")[1])
    train,held=set(cal["trainingSourceIds"]),set(cal["holdoutSourceIds"])
    assert {s for s,_ in selection}==train|held and not train&held
    section,mapping=helper["section"],helper["map_section"]

    with ExitStack() as context:
        frames,headers,alldq,native,ccd,clean={},{},{},{},{},{}
        for e,r in reduced.items():
            raw_file=RAW/raw[e]["rawId"]["file"]
            helper["verify"](raw_file,raw[e]["rawId"]["sha256"])
            raw_fit=context.enter_context(fits.open(raw_file,memmap=False))
            red=context.enter_context(fits.open(RECOVERED/r["scienceSubset"]["name"],memmap=False))
            hdr=red[1].header
            assert (hdr["LTM1_1"],hdr["LTM2_2"],hdr["LTV1"],hdr["LTV2"])==(1,1,-1,-1)
            assert red[0].header["EXPNUM"]==raw_fit[0].header["EXPNUM"]==e
            assert red[1].header["CCDNUM"]==raw_fit[1].header["CCDNUM"]==37
            read_row=dict(scienceDetector=r["scienceSubset"],fullMask=r["fullMask"],
                          detectorsContainingSource=[dict(actualFitsHduIndex=r["actualHduIndex"])])
            frame=photo["prepare"](RECOVERED,read_row)
            frames[e],headers[e],alldq[e],native[e]=frame,hdr,frame[1],raw_fit[1]
            ccd[e]=section(red[0].header["CCDSEC"])
            clean[e]=np.where(frame[1]==0,frame[0],np.nan)

        def stellar(position):
            values={}
            for e in (SHORT,LONG):
                frame=frames[e]
                p=psf["width"](clean[e],frame[2],position,0)
                c=frame[2].pixel_to_world(*p["centroidXY"])
                phot,=photo["measure"](frame,c,(2.5,))
                if not phot["eligibleForPhotometricComparison"]:
                    raise ValueError("Ineligible stellar aperture")
                a=aperture_peak(frame,c,headers[e],ccd[e],native[e],helper)
                if a["amplifier"]!="A" or a["dirtyDQInPeakAperture"] or a["pixelCountAtOrAboveThreshold"]:
                    raise ValueError("Aperture is not clean in amplifier A in both exposures")
                values[e]=(a|{"netFluxPerSecond":phot["netFluxPerSecond"]},c)
            gap=float(values[SHORT][1].separation(values[LONG][1]).arcsec)
            if gap>.5:
                raise ValueError("Fitted centroids differ by more than 0.5 arcsec")
            a,b=(values[e][0] for e in (SHORT,LONG))
            return dict(short=a,long=b,centroidGapArcsec=gap,ratio=b["netFluxPerSecond"]/a["netFluxPerSecond"])

        calibrators,rejected={},{}
        for sid,p in selection:
            try:
                calibrators[sid]=stellar(p)|{"cohort":"training" if sid in train else "held"}
            except ValueError as exc:
                rejected[sid]=str(exc)
        training=[r for r in calibrators.values() if r["cohort"]=="training"]
        tests=[r for r in calibrators.values() if r["cohort"]=="held"]
        assert len(training)>=3 and len(tests)>=2
        scale=float(np.median([r["ratio"] for r in training]))
        r=native[LONG]
        (left,right),(top,bottom)=section(r.header["DATASECA"])
        amp=r.data[top-1:bottom,left-1:right]
        threshold=float(r.header["SATURATA"])
        found=(amp>=threshold*LOWER)&(amp==maximum_filter(amp,size=7,mode="nearest"))
        y,x=np.nonzero(found)
        excluded,candidates=[],[]
        for rx,ry in zip(x+left,y+top,strict=True):
            peak=float(r.data[ry-1,rx-1])
            phys=mapping([rx,ry],section(r.header["DATASEC"]),section(r.header["DETSEC"]))
            xy=mapping(phys,section(r.header["DETSEC"]),ccd[LONG])-2
            xx,yy=map(int,xy)
            entry=dict(rawXY1Based=[int(rx),int(ry)],peakADU=peak,peakFractionOfThreshold=peak/threshold)
            if not (0<=yy<frames[LONG][0].shape[0] and 0<=xx<frames[LONG][0].shape[1]):
                excluded.append(entry|{"reason":"Outside calibrated image"})
                continue
            p=frames[LONG][2].pixel_to_world(xx,yy)
            entry.update(nebulousCenterDistanceArcsec=float(p.separation(TARGET).arcsec),
                         centerDQ=int(alldq[LONG][yy,xx]))
            if peak>=threshold or entry["nebulousCenterDistanceArcsec"]<=5 or entry["centerDQ"]!=0:
                excluded.append(entry|{"reason":"Above threshold, nebular aperture, or nonzero DQ"})
                continue
            try:
                values=stellar(p)
                candidates.append(entry|dict(positionDeg=[float(p.ra.deg),float(p.dec.deg)],**values,
                                             relativeToFaintTraining=values["ratio"]/scale-1))
            except ValueError as exc:
                excluded.append(entry|{"reason":str(exc)})
        assert len(excluded)+len(candidates)==len(x)
    return dict(schema="BKL046_SMP31_N6_NEAR_THRESHOLD_POINT_SOURCE_CENSUS_V1",pins=PINS,
                processingVersion="vx",sameAmplifier="A",longExposure=LONG,shortExposure=SHORT,
                pixelsExamined=int(amp.size),candidateThresholdFraction=LOWER,rawThresholdADU=threshold,
                peakCandidatesNotAssumedIndependent=True,absoluteLinearityQualified=False,
                stellarScaleFromTraining=scale,trainingCount=len(training),heldCount=len(tests),
                calibrators=calibrators,excludedCalibrators=rejected,candidates=candidates,excluded=excluded,
                scientificClosure=False)


if __name__=="__main__":
    result=run()
    with Path(sys.argv[1]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")

