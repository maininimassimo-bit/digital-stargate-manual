"""Freeze nearly cotargeted CCD08 pairs using the public exposure inventory."""
import csv
from hashlib import sha256
import itertools
import json
from math import cos,hypot,radians
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROSTER=HERE.parent/"BKL046-ZTF-M20-Coppia-Indipendente-20261207"/"roster.csv"
PIN="9cced7aaba93aa1500bfa69ccc68d13355d7f78793eacb89f7c7810d881ffcb2"
DAYS=("20180708","20180709","20180731")
EXCLUDED={"20180708267083","20180709251007","20180731263356"}
raw=ROSTER.read_bytes()
if sha256(raw).hexdigest()!=PIN:
    raise ValueError("Frozen archive roster differs")
rows=list(csv.DictReader(raw.decode("utf-8-sig").splitlines()))
pairs=[]
for day in DAYS:
    eligible=[r for r in rows if r["filefracday"].startswith(day) and r["filefracday"] not in EXCLUDED
              and r["infobits"]=="0" and float(r["exptime"])==30 and r["ccdid"]=="8"
              and r["qid"]=="1" and r["filtercode"]=="zr" and r["field"]=="282"]
    candidates=[]
    for a,b in itertools.combinations(eligible,2):
        df=lambda key: abs(float(a[key])-float(b[key]))
        elapsed=df("obsjd")*86400
        pointing=3600*hypot(df("crval1")*cos(radians(float(a["crval2"]))),df("crval2"))
        if 28<elapsed<100 and df("seeing")<=.2 and df("airmass")<.014 and pointing<=.25:
            refs=sorted((a["filefracday"],b["filefracday"]))
            candidates.append((pointing,elapsed,refs))
    if not candidates:
        raise ValueError(f"No metadata-qualified pair for {day}")
    pointing,elapsed,refs=min(candidates)
    pairs.append(dict(day=day,metadataOptions=len(candidates),ref=refs,
                      pointingArcsec=pointing,separationSeconds=elapsed))
payload=dict(schema="BKL046_ZTF_OBSERVED_PAIR_EFFECTIVE_GAIN_PROTOCOL_V1",rosterSha256=PIN,pairs=pairs,
             ccd=8,qid=1,minimumHalfMaskedSupport=.5,maximumWindowCornerMisalignmentPx=.5,
             maximumRelativeLevelChange=.03,selectionUsesPixelValues=False,
             archiveQueryWindowRawFlatJd=[2458290,2458292],isControlledFlatPhotonTransfer=False)
with (HERE/"protocollo.json").open("x",encoding="utf-8",newline="\n") as writer:
    json.dump(payload,writer,sort_keys=True,indent=2,allow_nan=False)
    writer.write("\n")
