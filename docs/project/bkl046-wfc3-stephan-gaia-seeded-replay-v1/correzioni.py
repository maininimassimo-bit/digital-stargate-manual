from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

EE_PIN="8b885d2cb2ed9558febe1acc5fe47893586432727fa4f17881cfb87ca9696bbe"

def main():
    root,official,out=map(Path,sys.argv[1:])
    raw=(root/"riscontro.json").read_bytes()
    if raw!=(root/"replay.json").read_bytes():
        raise ValueError("Gaia-seeded replay differs")
    updated_bytes=official.read_bytes()
    if sha256(updated_bytes).hexdigest()!=EE_PIN:
        raise ValueError("STScI 2026 derived predictions changed")
    spec=json.loads(updated_bytes)
    measured=json.loads(raw)
    all_ids=Counter()
    grouped={}
    original_count=0
    for field in measured["fields"]:
        for row in field["sources"]:
            if "colorChangeMmag" not in row:
                continue
            all_ids[row["source"]]+=1
            original_count+=int(all(x["strict"]=="ACCEPTED" for x in row["bands"].values()))
            grouped.setdefault(str(field["chip"]),[]).append(row)
    output={}
    for chip,rows in grouped.items():
        metrics={}
        for color in rows[0]["colorChangeMmag"]:
            predictions=dict(zero=0,legacy007=spec["previousColorPredictionsMmag"]["2"][color],
                             revised2026=spec["updatedColorPredictionsMmag"]["2"][color])
            values=[x["colorChangeMmag"][color] for x in rows]
            metrics[color]={method:dict(medianAbsolute=median(abs(x-pred) for x in values))
                            for method,pred in predictions.items()}
        output[chip]=dict(candidates=len(rows),independentHSTPrograms=1,metrics=metrics)
    result=dict(sourceReportSha256=sha256(raw).hexdigest(),calibrationReportSha256=EE_PIN,
                wholeFrameTableUsed="2",scientificClosures=0,originalThreshold3BandPass=original_count,
                diagnosticOccurrences=sum(all_ids.values()),distinctGaiaIds=len(all_ids),byPhysicalChip=output)
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,sort_keys=True,indent=2,allow_nan=False)
        f.write("\n")
    print(json.dumps(result,sort_keys=True))
if __name__=="__main__":
    main()

