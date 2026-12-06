"""Search the full raw B amplifier for observed bright SMP31 linearity controls."""
from csv import DictReader
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys

from astropy.coordinates import SkyCoord
from astropy.io import fits
import numpy as np
from scipy.ndimage import maximum_filter

ROOT=Path(__file__).parent.parent
PRIOR=ROOT/"BKL046-DeMCELS-SMP31-linearita-copertura-stelle-20261206"
PRIOR_SHA="12744ebb724900f57c1f1c3757c163f238a3983c83727f486280da80f4af88f4"
PRIOR_REPORT_SHA="8986b6e95cbe6f63d03d5cbc3c84ffdf94dfa9bd53724eb82e9efc2a6a786711"
TARGET=SkyCoord(77.3342916667,-67.7903333333,unit="deg")
LOWER=.75


def checked(path,pin):
    blob=path.read_bytes()
    if sha256(blob).hexdigest()!=pin:
        raise ValueError(f"{path.name}: fingerprint differs")
    return blob


def run():
    file=PRIOR/"verifica.py"
    source={"__name__":"fixed_source","__file__":str(file)}
    exec(compile(checked(file,PRIOR_SHA),str(file),"exec"),source)
    common=source["program"](source["REC"],source["REC_SHA"])
    helper=source["program"](source["RAW"]/"misura.py",source["RAW_CODE_SHA"])
    photo,psf=(common["program"](q) for q in ("photometry","psf"))
    baseline=json.loads(checked(PRIOR/"riscontro.json",PRIOR_REPORT_SHA))
    values=[r["relativeFluxPerSecond"] for r in baseline["stars"]
            if r["cohort"]=="training" and r.get("sameAmplifier") and r["long"]["amplifier"]=="B"]
    assert len(values)==9
    scale=float(np.median(values))
    refcatalog=list(DictReader(StringIO(common["read"]("catalog")[1].decode("utf-8-sig"))))
    catalog_positions=SkyCoord([float(r["ra"]) for r in refcatalog],[float(r["dec"]) for r in refcatalog],unit="deg")
    records={r["measurement"]["exposureNumber"]:r for r in json.loads(common["read"]("detectors")[1])["observations"]}
    extracts={r["exposure"]:r for r in json.loads(checked(source["RAW"]/"raw-detectors.json",source["SELECT_SHA"]))["exposures"]}
    validated={r["exposure"]:r for r in json.loads(checked(source["RAW"]/"confronto.json",source["EQUALITY_SHA"]))["observed"]}
    eyes={e:photo["prepare"](common["DETECTORS"],records[e]) for e in (809831,809856)}
    assert len(eyes)==2
    raw_item=extracts[809856]
    assert raw_item["sha256"]==validated[809856]["selectionSha256"]
    path=source["RAW"]/raw_item["file"]
    checked(path,raw_item["sha256"])
    path_reduced=common["DETECTORS"]/records[809856]["scienceDetector"]["name"]
    checked(path_reduced,records[809856]["scienceDetector"]["sha256"])
    raw_short_spec=extracts[809831]
    assert raw_short_spec["sha256"]==validated[809831]["selectionSha256"]
    path_short=source["RAW"]/raw_short_spec["file"]
    checked(path_short,raw_short_spec["sha256"])
    path_short_reduced=common["DETECTORS"]/records[809831]["scienceDetector"]["name"]
    checked(path_short_reduced,records[809831]["scienceDetector"]["sha256"])

    with fits.open(path,memmap=False) as stack, fits.open(path_reduced,memmap=False) as reduced,          fits.open(path_short,memmap=False) as short_stack, fits.open(path_short_reduced,memmap=False) as short_reduced:
        raw=stack[1]
        assert stack[0].header["EXPNUM"]==reduced[0].header["EXPNUM"]==809856
        assert short_stack[0].header["EXPNUM"]==short_reduced[0].header["EXPNUM"]==809831
        assert raw.header["CCDNUM"]==reduced[1].header["CCDNUM"]==25
        threshold=float(raw.header["SATURATB"])
        section=helper["section"]
        mapping=helper["map_section"]
        ccd=section(reduced[0].header["CCDSEC"])
        hdr=reduced[1].header
        assert (hdr["LTM1_1"],hdr["LTM2_2"],hdr["LTV1"],hdr["LTV2"])==(1,1,-1,-1)
        assert tuple(abs(a-b)-1 for a,b in ccd)==eyes[809856][0].shape[::-1]
        (left,right),(top,bottom)=section(raw.header["DATASECB"])
        amp=raw.data[top-1:bottom,left-1:right]
        local=(amp>=threshold*LOWER)&(amp==maximum_filter(amp,size=7,mode="nearest"))
        y,x=np.nonzero(local)
        in_range=[]
        excluded=[]
        for ax,ay in zip(x+left,y+top,strict=True):
            peak=float(raw.data[ay-1,ax-1])
            phys=mapping([ax,ay],section(raw.header["DATASEC"]),section(raw.header["DETSEC"]))
            xy=mapping(phys,section(raw.header["DETSEC"]),ccd)-2
            yy,xx=int(xy[1]),int(xy[0])
            entry={"rawXY1Based":[int(ax),int(ay)],"rawPeakADU":peak,"fractionOfThreshold":peak/threshold}
            if not (0<=yy<eyes[809856][0].shape[0] and 0<=xx<eyes[809856][0].shape[1]):
                excluded.append(entry|{"reason":"Outside reduced CCD support"})
                continue
            sky=eyes[809856][2].pixel_to_world(xx,yy)
            entry.update(separationFromNebulaArcsec=float(sky.separation(TARGET).arcsec),
                         calibratedDQ=int(eyes[809856][1][yy,xx]))
            if entry["separationFromNebulaArcsec"]<=5:
                excluded.append(entry|{"reason":"SMP31 source aperture"})
                continue
            if peak>=threshold:
                excluded.append(entry|{"reason":"At or above raw threshold"})
                continue
            if entry["calibratedDQ"]!=0:
                excluded.append(entry|{"reason":"Flagged center in calibrated image"})
                continue
            candidate=entry|{"skyDegrees":[float(sky.ra.deg),float(sky.dec.deg)]}
            idx,sep,_=sky.match_to_catalog_sky(catalog_positions)
            candidate["nearestArchivedGaiaArcsec"]=float(sep.arcsec)
            candidate["gaiaSourceId"]=refcatalog[int(idx)]["source_id"] if sep.arcsec<=1 else None
            try:
                widths={}
                flux={}
                for e,frame in eyes.items():
                    clean=np.where(frame[1]==0,frame[0],np.nan)
                    fit=psf["width"](clean,frame[2],sky,0)
                    center=frame[2].pixel_to_world(*fit["centroidXY"])
                    phot,=photo["measure"](frame,center,(2.5,))
                    if not phot["eligibleForPhotometricComparison"]:
                        raise ValueError("Aperture photometry rejected")
                    widths[e]=(center,fit["covarianceSkyArcsec2"])
                    flux[e]=phot["netFluxPerSecond"]
                short_headroom=source["sample"](eyes[809831],widths[809831][0],short_reduced[1].header,
                    section(short_reduced[0].header["CCDSEC"]),short_stack[1],helper)
                if (short_headroom["amplifier"]!="B" or short_headroom["dirtyDQInPeakAperture"]!=0 or
                    short_headroom["pixelCountAtOrAboveThreshold"]):
                    raise ValueError("Short exposure lacks clean matching amplifier pixels")
                gap=float(widths[809831][0].separation(widths[809856][0]).arcsec)
                if gap>.5:
                    raise ValueError("Fitted centroids differ by more than 0.5 arcsec")
                candidate.update(shortExposurePeakADU=short_headroom["rawPeakADU"],centroidSeparationArcsec=gap,
                                 fractionalDifferenceFromFaintStarScale=flux[809856]/(flux[809831]*scale)-1,
                                 detectedInBothPoses=True)
            except ValueError as exc:
                candidate["reason"]=str(exc)
            in_range.append(candidate)
    return {"schema":"BKL046_SMP31_FULL_AMPLIFIER_NEAR_SATURATION_SEARCH_V1",
            "sourcePriorSha256":PRIOR_REPORT_SHA,"fullAmpBPixelsScanned":int(amp.size),
            "candidateThresholdFraction":LOWER,"clipThresholdADU":threshold,
            "rawLocalMaximaAtOrAboveSearchFloor":len(x),"excluded":excluded,"candidates":in_range,
            "fitsAreCandidatePointSourceChecks":True,"absoluteLinearityQualified":False,"scientificClosure":False}


if __name__=="__main__":
    with Path(sys.argv[1]).open("x", encoding="utf-8",newline="\n") as out:
        json.dump(run(),out,indent=2,allow_nan=False)
        out.write("\n")
