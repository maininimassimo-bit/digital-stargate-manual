"""Measure nearby full-frame UVIS amplifier C bias levels in the reference overscan."""
import hashlib
import json
from pathlib import Path
import sys

HERE=Path(__file__).parent
TARGET=HERE.parent/"BKL046-F656N-NGC1850-RAW-overscan-20261205"/"ibch01ttq_raw.fits"
PINS={
    "ingressi.json":"0cb1750bbfa6b68f76a8f37b4a63c925de31b77d1084713c48c13bfc9d7b4a74",
    "q911321oi_osc.fits":"7cfb2f805a67a2964aa3f08d7c5ffb32fc2d6fd008156f0e1801f9da8386833b",
    "target":"c0c3ca92f058a0f1a2bd3dd8df6a0a92eb95a66066e5b26a78548ee0d9472e76",
    "catalogue":"48219c5bcbca1fc23175d996be5f4f4b633b2db6b9d99356bd91e796f8ca8203",
    "products":"bd969917cf54cf41463f87b5de26819aa13dc5067e0dc6ffbf260b012eeb9134",
}


def pinned(path,wanted):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream,"sha256").hexdigest()!=wanted:
            raise ValueError(f"Pin differs: {path.name}")
    return path


def main():
    sys.path.insert(0,sys.argv[1])
    import numpy as np
    from astropy.io import fits

    cat=json.loads(pinned(HERE/"risposta.json",PINS["catalogue"]).read_bytes())
    prods=json.loads(pinned(HERE/"prodotti-bias.json",PINS["products"]).read_bytes())
    ingress=json.loads(pinned(HERE/"ingressi.json",PINS["ingressi.json"]).read_bytes())
    if cat["totalResults"]!=30 or sum(r["sci_targname"]=="BIAS" for r in cat["results"])!=11:
        raise ValueError("Catalogue scope differs")
    archived={r["filename"] for r in prods["products"] if r["access"]=="PUBLIC" and r["file_suffix"]=="RAW"}
    if len(ingress)!=6 or not {r["root"]+"_raw.fits" for r in ingress}<=archived:
        raise ValueError("RAW exposure set differs")

    with fits.open(pinned(TARGET,PINS["target"]),memmap=True) as image:
        primary=image[0].header
        science,=(h.header for h in image if h.name=="SCI" and h.header["CCDCHIP"]==2)
        if primary["CCDAMP"]!="C" or not primary["SUBARRAY"]:
            raise ValueError("Target readout differs")
        t0=primary["EXPSTART"]
        y0=-int(science["LTV2"])
        y1=y0+science["NAXIS2"]
        gain=primary["CCDGAIN"]
        oscntab=primary["OSCNTAB"]

    with fits.open(pinned(HERE/"q911321oi_osc.fits",PINS["q911321oi_osc.fits"]),memmap=True) as reference:
        row,=(r for r in reference[1].data if r["CCDAMP"].strip()=="ABCD" and r["CCDCHIP"]==2
              and r["BINX"]==1 and r["BINY"]==1 and r["NX"]==4206 and r["NY"]==2070)
        first,last=int(row["BIASSECTA1"]),int(row["BIASSECTA2"])
        if (first,last)!=(18,25) or y1>2070-int(row["TRIMY2"]):
            raise ValueError("Physical overscan selection differs")

    stats=[]
    for item in ingress:
        root=item["root"]
        path=pinned(HERE/(root+"_raw.fits"),item["sha256"])
        with fits.open(path,memmap=False) as image:
            head=image[0].header
            sci,=(h for h in image if h.name=="SCI" and h.header["CCDCHIP"]==2)
            if (head["CCDAMP"]!="ABCD" or head["CCDGAIN"]!=gain or head["SUBARRAY"] or head["EXPTIME"]!=0
                    or head["OSCNTAB"]!=oscntab or sci.shape!=(2070,4206)):
                raise ValueError(f"Bias configuration differs: {root}")
            patch=sci.data[y0:y1,first-1:last]
            if patch.shape!=(y1-y0,last-first+1):
                raise ValueError("Unexpected overscan dimensions")
            row_medians=np.median(patch,axis=1)
            lo,hi=np.quantile(row_medians,[.1,.9])
            stats.append(dict(root=root,mjd=head["EXPSTART"],hoursFromTarget=(head["EXPSTART"]-t0)*24,
                              medianDn=float(np.median(row_medians)),rowP10Dn=float(lo),rowP90Dn=float(hi),
                              originalSha256=item["sha256"]))
    before=max((r for r in stats if r["mjd"]<t0),key=lambda r:r["mjd"])
    after=min((r for r in stats if r["mjd"]>t0),key=lambda r:r["mjd"])
    fraction=(t0-before["mjd"])/(after["mjd"]-before["mjd"])
    interpolation=before["medianDn"]+fraction*(after["medianDn"]-before["medianDn"])
    report=dict(schema="BKL046_NGC1850_C_OVERSCAN_FULL_FRAME_TEMPORAL_CONTROLS_V1",
                pins=PINS,targetMjd=t0,pixelColumnsFitsInclusive=[first,last],arrayRowsPythonHalfOpen=[y0,y1],
                nominalGain=gain,calibrationDefaultDn=2503.3,exposures=stats,
                nearestBefore=before["root"],nearestAfter=after["root"],
                bracketInterpolationDn=interpolation,controlMedianRangeDn=[min(r["medianDn"] for r in stats),
                                                                       max(r["medianDn"] for r in stats)],
                targetReadout="single amplifier subarray",controlReadout="four-amplifier full-frame",
                readoutModeTransferValidated=False,backgroundReconstructionApplied=False,scientificClosures=0)
    with Path(sys.argv[2]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
    print(json.dumps(report),flush=True)


if __name__=="__main__":
    main()