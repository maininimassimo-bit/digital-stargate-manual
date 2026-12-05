"""Confirm how the pipeline determined the bias of the 2010 UVIS2 subarray."""
import hashlib
import json
from pathlib import Path
import sys

HERE=Path(__file__).parent
FLT=HERE.parent/"BKL046-SPCC-WFC3-conteggi-v667/ibch01ttq_flt.fits"
PINS={
    "raw":"c0c3ca92f058a0f1a2bd3dd8df6a0a92eb95a66066e5b26a78548ee0d9472e76",
    "flt":"b11dcfba1b3908f5a2a34fc205cc4538e88661d175bd36c1c906b62eae95392f",
    "trailer":"5dacf0449761b966836d4269e12a1ca31ddc310470f9aa0fda73f4a22e3dc98d",
    "rawHeader":"45e0e53d0662abfcd5c91d9a9771c72c8cb102043fa26c89796875be9973a922",
}


def pinned(path, digest):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream,"sha256").hexdigest()!=digest:
            raise ValueError(f"Pin differs: {path.name}")
    return path


def main():
    sys.path.insert(0,sys.argv[1])
    from astropy.io import fits
    raw=pinned(HERE/"ibch01ttq_raw.fits",PINS["raw"])
    with raw.open("rb") as stream:
        if hashlib.sha256(stream.read(65536)).hexdigest()!=PINS["rawHeader"]:
            raise ValueError("Archived RAW header range differs")
    controls=("ROOTNAME","SUBARRAY","CCDAMP","FILTER","OSCNTAB","CCDTAB","BIASFILE")
    geometry=("NAXIS1","NAXIS2","LTV1","LTV2","CCDCHIP")
    with fits.open(raw) as before, fits.open(pinned(FLT,PINS["flt"])) as after:
        a,b=before[0].header,after[0].header
        if any(a[k]!=b[k] for k in controls):
            raise ValueError("RAW and FLT identity differ")
        i,j=(next(h.header for h in item if h.name=="SCI" and h.header["CCDCHIP"]==2)
             for item in (before,after))
        if tuple(i[k] for k in geometry)!=tuple(j[k] for k in geometry):
            raise ValueError("RAW and FLT geometry differ")
        if not b["SUBARRAY"] or b["BLEVCORR"]!="COMPLETE" or b["BIASLEVC"]!=2503.3:
            raise ValueError("Calibrated bias metadata differs")
        summary={k:b[k] for k in controls+("CAL_VER","BLEVCORR","BIASCORR","BIASLEVC","ATODGNC")}
        summary.update({k:j[k] for k in geometry+("MEANBLEV",)})
    with fits.open(pinned(HERE/"ibch01ttq_trl.fits",PINS["trailer"])) as trailer:
        lines=trailer["trl"].data["TEXT_FILE"]
        checks={
            "overscanInsufficient":sum("Overscan region is too small to do BLEVCORR" in line for line in lines),
            "ccdTableDefaultApplied":sum("Default bias level from CCDTAB was subtracted" in line for line in lines),
            "amplifierCValue":sum("bias level of 2503.3 was subtracted for AMP C" in line for line in lines),
        }
        if any(count!=1 for count in checks.values()):
            raise ValueError("Expected distinct pipeline trailer markers missing")
    result=dict(schema="BKL046_NGC1850_RAW_SUBARRAY_BIAS_PROVENANCE_V1",pins=PINS,
                instrument=summary,pipelineTrailerChecks=checks,
                defaultBiasDn=2503.3,observationSpecificOverscanBiasRecovered=False,
                physicalSkyBackgroundEstablished=False,scientificClosures=0)
    with Path(sys.argv[2]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,sort_keys=True,indent=2)
        out.write("\n")


if __name__=="__main__":
    main()