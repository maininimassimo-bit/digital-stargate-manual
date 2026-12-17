"""Compare the GO-9433 fitted count-rate scale with Deep47Tuc injection results."""
from hashlib import sha256
import io
import json
from math import log10
from pathlib import Path
from statistics import median
import sys


HERE=Path(__file__).resolve().parent
BASE=HERE.parent
PINS={
 "forced":"7f245666ae456fe26dc34cbbe3143f9631420862b06423d05b2a5e0fad263560",
 "original":"e8103c9c4ab3853cafda50e0d336be7c58e60b9cc0ab27c325caf0a208f0dc31",
 "repeat":"8897587526d724727d63845d8d83214304420c274e99a07bea9f43be7dd981f7",
 "deep":"d529daec7a8c6c1aea609c89b7f1969ba27324e696762898e207e60e44849e8b",
 "model":"6a8d9af2f12d7961686a58c95584faea0132f277eee5592a87412577eca8a892",
 "2003-01-13":"49ae00fc1364139a81f9c44af354ac4e4dcf10c80deda85303ea5d3df3d7e1ce",
 "2003-02-09":"9289823ae85b88b16649efae8714473ec15d5de3e538359c1d472cccd6ad3f4f",
}
ZPT_ENDPOINT="https://vtbopx9sf3.execute-api.us-east-1.amazonaws.com/main/single-filter-resource"


def read(path,key):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=PINS[key]:
        raise ValueError(f"Pin differs: {key}")
    return raw


def main():
    report=Path(sys.argv[1])
    sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
    from astropy.io import fits
    import numpy as np

    zpt={}
    for day in ("2003-01-13","2003-02-09"):
        release=json.loads(read(HERE/f"acs-{day}.json",day))
        if len(release["rows"])!=1 or release["rows"][0][:2]!=["WFC","F606W"]:
            raise ValueError("Unexpected STScI zero-point response")
        lam,flam,st,vega,ab=map(float,release["rows"][0][2:])
        zpt[day]=dict(pivotAngstrom=lam,flam=flam,st=st,vega=vega,ab=ab)

    original=BASE/"bkl046-ngc104-go9433-fits-v756"
    repeat=BASE/"bkl046-ngc104-go9433-repeat-v763"
    header_log={}
    for root,key in ((original,"original"),(repeat,"repeat")):
        manifest=json.loads(read(root/"fits-manifest.json",key))
        for row in manifest:
            file=root/row["file"]
            with file.open("rb") as stream:
                prefix=stream.read(28800)
            if sha256(prefix).hexdigest()!=row["prefixSha256"] or file.stat().st_size!=row["bytes"]:
                raise ValueError("Archive header provenance changed")
            with fits.open(file,mode="readonly",memmap=True) as hd:
                day=hd[0].header["DATE-OBS"]
                first=hd["SCI",1].header
                second=hd["SCI",2].header
                flam,lam=first["PHOTFLAM"],first["PHOTPLAM"]
                if hd[0].header["FILTER1"]!="F606W" or first["BUNIT"]!="ELECTRONS" or second["BUNIT"]!="ELECTRONS" \
                   or max(abs(second["PHOTFLAM"]/flam-1),abs(flam/zpt[day]["flam"]-1))>1e-4:
                    raise ValueError("Instrument configuration does not match the calibration")
                ab_header=-2.5*log10(flam)-5*log10(lam)-2.408
                if abs(ab_header-zpt[day]["ab"])>.003:
                    raise ValueError("AB zero-point disagreement")
                header_log[row["root"]]=dict(day=day,exposureSeconds=hd[0].header["EXPTIME"],
                                              photflam=flam,photplamAngstrom=lam,abFromHeader=ab_header)

    psf=BASE/"DSG-Shared-BKL046-NGC6341-ePSF-05c71a37d6ea"/"STDPSF_ACSWFC_F606W_SM3.fits"
    grid=fits.getdata(io.BytesIO(read(psf,"model"))).astype(float)
    if grid.shape!=(90,101,101):
        raise ValueError("Unexpected ePSF geometry")
    model_integrals=grid.sum(axis=(1,2))/16

    source=json.loads(read(BASE/"BKL046-GO9433-flusso-forzato-picchi-20261204"/"riscontro.json","forced"))
    deep=json.loads(read(BASE/"BKL046-Deep47Tuc-iniezioni-picchi-20261204"/"riscontro-finale.json","deep"))
    comparisons=[]
    for group in sorted(source["summary"]):
        events=[]
        for row in source["records"]:
            if row["evidenceClass"]!=group:
                continue
            for event in row["measurements"]:
                rate=event["signedElectronsPerSecond"]
                header=header_log[event["exposure"]]
                if header["exposureSeconds"]!=event["seconds"]:
                    raise ValueError("Exposure duration mismatch")
                if rate>0 and event["seconds"]==340:
                    point=zpt[header["day"]]
                    events.append(dict(occurrence=row["occurrence"],exposure=event["exposure"],rate=rate,
                                       vegaEquivalent=point["vega"]-2.5*log10(rate),
                                       abEquivalent=point["ab"]-2.5*log10(rate)))
        median_vega=median(row["vegaEquivalent"] for row in events)
        comparisons.append(dict(group=group,positiveLongFits=len(events),medianVegaEquivalent=median_vega,
             rangeVegaEquivalent=[min(row["vegaEquivalent"] for row in events),max(row["vegaEquivalent"] for row in events)],
             medianABEquivalent=median(row["abEquivalent"] for row in events),measured=events))

    injections={}
    for magnitude in (20,21,22):
        cases=[selection for row in deep["targets"] for variant in row["injection"]
               for selection in variant["results"] if selection["inputMagnitude"]==magnitude]
        injections[str(magnitude)]=dict(combinations=len(cases), recoveredWithinHalfMagnitude=sum(
            row["withinHalfMagnitude"] for row in cases),totalInjections=50*len(cases))
    result=dict(schema="BKL046_GO9433_DEEP47TUC_PHOTOMETRIC_SCALE_V1",pins=PINS,
                calibrationEndpoint=ZPT_ENDPOINT,calibrationByDate=zpt,headerReadback=header_log,
                oversampledEpsfApproximateIntegralRange=[float(model_integrals.min()),float(model_integrals.max())],
                conditionalMagnitudeComparison=comparisons,f606wEmpiricalInjectionComparison=injections,
                apparentMagnitudesAreConditionalEquivalents=True,calibratedNonDetectionLimitQualified=False,
                scientificClosures=0,nativeExecutions=0)
    with report.open("x",encoding="utf-8") as file:
        json.dump(result,file,indent=2,sort_keys=True,allow_nan=False)
        file.write("\n")
    print(json.dumps([{key:value for key,value in row.items() if key!="measured"} for row in comparisons]))


if __name__=="__main__":
    main()
