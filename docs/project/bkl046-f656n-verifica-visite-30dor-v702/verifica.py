"""Evaluate the frozen v700 interval calibration on 30 Doradus visit pairs."""
import hashlib
import json
from pathlib import Path
import sys
import warnings

PROTOCOL="a1242744324cc612e6900d76a09e6676eb01c0497afa6a17140e0cef2dd490b3"
SELECTION="0e534f3650f8bc77b0baf29e4c904f9bbe6f6471a6f13a6bb11fa7b3c2cd1db4"
EVALUATOR="bbdc567b1a60b5c870977edb049e766d5024d5ca391b9148278d2272df3e4cd0"


def checked(path,pin):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream,"sha256").hexdigest()!=pin:
            raise ValueError(f"Hash mismatch: {path.name}")
    return path


def namespace(path,pin):
    env=dict(__name__="loaded",np=np,fits=fits,WCS=WCS,Time=Time,cKDTree=cKDTree)
    exec(compile(checked(path,pin).read_bytes(),path.name,"exec"),env)
    return env


def check_exposure(path,row,archived_header):
    with path.open("rb") as stream:
        observed=hashlib.sha256(stream.read(57600)).hexdigest()
    if path.stat().st_size!=row["bytes"] or observed!=archived_header["headerSha256"]:
        raise ValueError(f"Image prefix or size differs: {row['root']}")
    h=fits.getheader(path)
    if (h["ROOTNAME"].lower()!=row["root"] or h["PROPOSID"]!=11360 or h["FILTER"]!="F656N"
        or h["DATE-OBS"]!=archived_header["date"] or h["EXPTIME"]!=archived_header["exposure"]
        or h["PCTECORR"]!="COMPLETE" or h["SUBARRAY"]):
        raise ValueError(f"Unexpected exposure metadata: {row['root']}")


def main(root,work):
    protocol=json.loads(checked(work/"protocollo.json",PROTOCOL).read_bytes())
    geometry=json.loads(checked(work/"geometria.json",protocol["geometrySha256"]).read_bytes())
    checked(work/"selezione.json",protocol["selectionSha256"])
    prior=json.loads(checked(root/"BKL046-NGC1850-F656N-incertezza-relativa-v700/riscontro.json",
                            protocol["calibrationSha256"]).read_bytes())
    evaluate=namespace(root/"BKL046-F656N-verifica-visite-Omega-v701/verifica-visite.py",EVALUATOR)
    select=namespace(work/"seleziona.py",SELECTION)
    measure=namespace(root/"BKL046-NGC1850-F656N-flussi-ripetuti-v699/misura-flussi.py",evaluate["ENGINE699"])
    ids,tracks=select["catalogue"](work/"gaia-mast-response.json")
    pam=fits.getdata(checked(root/"BKL046-SPCC-NGC1850-fotometria-v669/UVIS2wfc3_map.fits",evaluate["PAM"]))
    manifest_raw=(work/"ingressi.json").read_bytes()
    manifest=json.loads(manifest_raw)
    inputs={row["root"]:(row["file"],row["sha256"]) for row in manifest}
    if set(inputs)!=set(geometry["headers"]) or len(manifest)!=len(inputs):
        raise ValueError("Unexpected image set")
    for row in manifest:
        check_exposure(root/row["file"],row,geometry["headers"][row["root"]])
    measure["FITS"]=inputs
    images={name:measure["load"](root,name,ids,tracks,pam) for name in sorted(inputs)}
    results={}
    for pair in protocol["verificationPairs"]:
        results[pair["name"]]=evaluate["compare"](images,pair,prior["withinPair"],protocol["minimumPerEstimationAndTest"])
    a,b=results.values()
    shared=len({r["source"] for r in a.get("verificationRows",[])}&{r["source"] for r in b.get("verificationRows",[])})
    print(json.dumps(dict(schema="BKL046-F656N-30Dor-transfer-v702",protocolSha256=PROTOCOL,
                          manifestSha256=hashlib.sha256(manifest_raw).hexdigest(),
                          candidateStars=len(ids),sharedVerificationSources=shared,
                          eligibleByExposure={k:sum(3 in row for row in img[1].values()) for k,img in images.items()},
                          results=results,scientificClosures=0),indent=2,allow_nan=False))


if __name__=="__main__":
    sys.path.insert(0,sys.argv[3])
    import numpy as np
    from astropy.io import fits
    from astropy.time import Time
    from astropy.wcs import FITSFixedWarning,WCS
    from scipy.spatial import cKDTree
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    main(Path(sys.argv[1]),Path(sys.argv[2]))
