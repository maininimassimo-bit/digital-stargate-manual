from hashlib import sha256
import json
from math import sqrt
from pathlib import Path
from statistics import median
import sys
root=Path(sys.argv[1])
reported=json.loads((root/"riepilogo.json").read_bytes())
raw=(root/"riscontro.json").read_bytes()
stars=json.loads(raw)
audited=[]
for field in reported["fields"]:
    label=field["field"]
    rows=stars[label]
    assert len(rows)==field["selection"]["ACCEPTED"]
    assert len({row["sourceId"] for row in rows})==len(rows)
    assert all(len({tuple(tile) for tile in row["calibrators"]})==4 for row in rows)
    assert all(row["delta"]==(row["fluxA"]-row["fluxB"])/sqrt(2) for row in rows)
    counts={}
    for name,key in (("local","localVariance"),("transferred","sourceVariance")):
        counts[name]=sum(row["delta"]**2<=4*row[key] for row in rows)
        expected=sum(round(b[name]["fractionWithinTwoSigma"]*b["stars"])
                     for b in field["bins"] if b["stars"])
        assert counts[name]==expected
    relative=[(r["fluxA"]-r["fluxB"])/r["meanFlux"] for r in rows if r["meanFlux"]>0]
    audited.append({"field":label,"stars":len(rows),"withinTwoSigma":counts,
                    "exploratoryMedianSignedFractionalDifference":median(relative)})
record={"detailsSha256":sha256(raw).hexdigest(),"auditedFields":audited,
        "stellarComparisons":sum(r["stars"] for r in audited),
        "withinTwoSigma":{name:sum(r["withinTwoSigma"][name] for r in audited)
                          for name in ("local","transferred")},
        "scientificClosure":False}
(root/"verifica.json").write_text(json.dumps(record,sort_keys=True,indent=2)+"\n",encoding="utf-8")
print(json.dumps(record))