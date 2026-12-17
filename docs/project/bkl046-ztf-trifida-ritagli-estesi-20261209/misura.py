"""Measure the independently recovered wider-night pair on the same Gaia roster."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import warnings

from astropy.coordinates import SkyCoord
from astropy.wcs import FITSFixedWarning
import numpy as np


HERE = Path(__file__).resolve().parent
OLD = HERE.parent/"BKL046-ZTF-Trifida-Fotometria-Centro-20261209"
RECEIPT_PIN = "e0eb306a2c0c99c8cc48948732099915ee882b41f023552397b1cd1caaf2b89b"
HELPER_PIN = "a52b7aa3ca805bc3f6079ea034c056b4ed64181804556d568925e86f4df3cf5b"
PREVIOUS_RESULT = "b406d8bda37f35885b4a4b14f672d4d6e01678a54900d7592c1e7354098a5ee9"
GROUPS = ("unconvolved","header","trainingMoments")


def pinned(file,digest):
    raw=file.read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(f"{file.name} differs")
    return raw


def summarize_test(comparison):
    return [dict(group=row["trainingGroup"],train=row["commonPhotometricTrain"],heldout=row["commonPhotometricTest"],
                 p90={key:{radius:stats["flux"][radius]["p90Abs"] for radius in ("3","7")}
                      | {"shape":stats["testMomentDifferenceArcsec2"]["p90Abs"]}
                      for key,stats in row["statistics"].items()})
            for row in comparison["folds"]]


def main(root):
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    code=OLD/"verifica.py"
    pinned(code,HELPER_PIN)
    old=runpy.run_path(str(code))
    receipt=json.loads(pinned(HERE/"recupero-singolo.json",RECEIPT_PIN))
    previous=json.loads(pinned(OLD/"riscontro.json",PREVIOUS_RESULT))
    if not receipt["complete"] or len(receipt["accepted"])!=4:
        raise ValueError("Both epochs require science and mask")
    lookup={(row["stamp"],row["role"]):row for row in receipt["accepted"]}
    expected_set={(id_,role) for id_ in receipt["pair"] for role in ("sciimg","mskimg")}
    if set(lookup)!=expected_set or any(row["geometry"]["minBorderPixels"]<14 for row in lookup.values()):
        raise ValueError("The fixed central footprint is incomplete")
    centre=SkyCoord(*old["CENTRE"],unit="deg")
    reference=old["epoch"](root,old["SCENES"][0],centre)[0]
    observed=[]
    alignment=[]
    for stamp in receipt["pair"]:
        photo,mask=(lookup[stamp,role] for role in ("sciimg","mskimg"))
        current={}
        for product in (photo,mask):
            found=[p/product["file"] for p in (HERE/"fits-verificati",HERE/"fits-recupero-mirato",HERE/"fits-recupero-singolo")
                   if (p/product["file"]).is_file()]
            if len(found)!=1:
                raise ValueError("Ambiguous FITS custody")
            pinned(found[0],product["sha256"])
            current[product["role"]]=str(found[0])
        scene=("",current["sciimg"],photo["sha256"],current["mskimg"],mask["sha256"])
        data,shift=old["epoch"](root,scene,centre)
        observed.append(data)
        alignment.append(shift)
    if {entry[3]["FIELDID"] for entry in observed}!={282} or {entry[3]["CCD_ID"] for entry in observed}!={11}:
        raise ValueError("Wrong detector for the independent pair")

    prior_engine=root/"BKL046-MARS-ZTF-notti-indipendenti-20261206"/"misura-coppie.py"
    pinned(prior_engine,"75e79687302283d579180bdedb930390640b411573480cb69c71461cea9bc78d")
    engine=runpy.run_path(str(prior_engine))
    locations=(
        ("BKL046-MARS-ZTF-epoche-controllo-20261206","misura-ripetibilita.py","e548a2d7d58295c5bf02068a7a38c5b3349bdaf19d2f116585d61aa088a71aaf"),
        ("BKL046-MARS-ZTF-epoche-riproduzione-pubblica-20261206","aperture.py","e3ca695769f26ec0a0fc5571611a52537a2c5497e34052d1b418dee2be02ecc9"),
        ("BKL046-MARS-ZTF-momenti-stellari-20261206","misura-momenti.py",engine["PINS"]["misura-momenti.py"]),
        ("BKL046-MARS-ZTF-kernel-empirico-20261206","collauda-flusso.py",engine["PINS"]["collauda-flusso.py"]),
    )
    modules=[]
    for folder,name,digest in locations:
        file=root/folder/name
        pinned(file,digest)
        modules.append(runpy.run_path(str(file)))
    roster=old["roster"](root,reference[2])
    if len(roster)!=previous["result"]["rosterCount"]:
        raise ValueError("Gaia roster changed")
    result=engine["measure_pair"](receipt["pair"],*observed,roster,reference[2],*modules)
    result.pop("empiricalMoments",None)
    prior_folds=previous["result"]["comparison"]["folds"]
    common=[]
    new_folds=result.get("comparison",{}).get("folds",[])
    for before,after in zip(prior_folds,new_folds):
        match=sorted({row["id"] for row in before["test"]} & {row["id"] for row in after["test"]})
        comparisons=[]
        if len(match)>=5 and before["statistics"] and after["statistics"]:
            for tested in (before,after):
                indexed={row["id"]:row for row in tested["test"]}
                p90=[]
                for idx,recipe in enumerate(GROUPS):
                    ratios=tested["statistics"][recipe]["trainFluxScale"]
                    p90.append({radius:float(np.quantile([abs(indexed[i]["ratios"][idx][radius]/ratios[radius]-1)
                                                          for i in match],.9)) for radius in ("3","7")})
                comparisons.append(dict(zip(GROUPS,p90,strict=True)))
        common.append(dict(group=before["trainingGroup"],count=len(match),p90AcrossPairs=comparisons))
    return dict(schema="BKL046_ZTF_TRIFID_WIDER_INDEPENDENT_NIGHT_PHOTOMETRY_V1",acquisitionSha256=RECEIPT_PIN,
                result=result,priorMetrics=summarize_test(previous["result"]["comparison"]),
                newMetrics=summarize_test(result["comparison"]) if "comparison" in result else [],
                rosterCount=len(roster),sameCentreAndSelection=True,independentNightPairs=True,
                detectorDiffersBetweenPairs=True,maskAlignments=alignment,
                commonSpatialHoldouts=common,nativeExecutions=0,scientificClosure=False)


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True,allow_nan=False))
