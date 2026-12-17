import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

here = Path(__file__).parent
sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits

root = here.parent
data = root / "BKL046-DECam-bordi-holdout-FITS-v519"
receipt = (data / "acquisizione.json").read_bytes()
sha = lambda v: hashlib.sha256(v).hexdigest()
if sha(receipt) != "95be935b891b20aaa8f2c5ed5d400be6490ab5590ea91d4e60620ef389efeafe":
    raise ValueError("Ricevuta InstCal difforme")
star_record = (root / "BKL046-DECam-S12-starflat-v530/riscontro.json").read_bytes()
if sha(star_record) != "bbfb1af8de94a6abab51d40ceaf9bf003e202ba94912d5ae038f2b3ac8c566ad":
    raise ValueError("Ricevuta star flat difforme")
star = json.loads(star_record)["starfil"]

stages = ("DESDCXTK","DESOSCN","DESBIAS","DESLINC","DESBPM","DESSAT","DESGAINC","DESFLAT","DESSTAR","DESBLEED")
labels = ("BIASFIL","BPMFIL","FLATFIL","STARFIL")
results = []
for visit, products in json.loads(receipt)["visits"].items():
    meta = products["sci"]
    path = data / meta["file"]
    with path.open("rb") as file:
        if hashlib.file_digest(file,"sha256").hexdigest() != meta["sha256"]:
            raise ValueError("Estratto FITS difforme")
    with fits.open(path,lazy_load_hdus=True) as image:
        primary = image[0].header
        hdr = image["S12"].header
        if hdr["CCDNUM"] != 23 or primary["PROCTYPE"] != "InstCal" or hdr["STARFIL"] != star:
            raise ValueError("Provenienza FITS difforme")
        stage_values = {k:hdr[k] for k in stages}
        files = {k:hdr[k] for k in labels}
        timings = {k:datetime.strptime(v,"%a %b %d %H:%M:%S %Y") for k,v in stage_values.items()}
        lag = int((timings["DESSTAR"] - timings["DESFLAT"]).total_seconds())
        if lag < 0:
            raise ValueError("Ordine dei marcatori inatteso")
        results.append({"visit":visit,"scienceSha256":meta["sha256"],"pipelineVersion":primary["PLVER"],
                        "fitsCalibrationFiles":files,"stageMarkers":stage_values,
                        "starMinusDomeStageSeconds":lag})

source = {"repository":"DarkEnergySurvey/pixcorrect",
          "commit":"7a1df5edefa8cc13f984d509eaf89ceed1b30a42",
          "starFlatBlob":"44d6bca652f49f0f604c6fcc39c08577e543623b",
          "flatCorrectBlob":"6572f8576e55176c6891cbab0c3774fe8b145fe6",
          "identityWithInstCalExecutableEstablished":False}
print(json.dumps({"schema":"BKL046_DECAM_INSTCAL_STAR_STAGE_TRACE_V1",
                  "science":results,"comparisonSource":source,
                  "operationalAlignmentQualified":False,"scientificClosure":False},
                 indent=2,sort_keys=True))
