from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

PRIOR = "2fe1d00e4f0e8df7bf0b426580541f3f49feafbcd8eb8b8ec38c2b97caa1fddf"


def main():
    root = Path(sys.argv[1])
    old = (root/"riscontro-precedente.json").read_bytes()
    if sha256(old).hexdigest() != PRIOR:
        raise ValueError("Historical report differs")
    new = json.loads((root/"riscontro.json").read_bytes())
    plan = json.loads((root/"protocollo.json").read_bytes())
    catalog = json.loads((root/"catalogo.json").read_bytes())
    earlier = [r for r in json.loads(old)["rows"] if r["target"] == "G191B2B"]
    later = new["rows"]
    a,b = ({r["visit"] for r in cohort} for cohort in (earlier,later))
    expected = {v["visit"] for star in catalog["stars"] if star["target"] == "G191B2B" for v in star["visits"]}
    spatial = set(plan["separateSpatialVisits"])
    if a & b or spatial & (a | b) or a | b | spatial != expected or a != set(plan["excludedPreviouslyScreenedVisits"]):
        raise ValueError("Screening groups do not reconstruct the frozen catalog")
    accepted = [r for r in new["triplets"] if r["state"] == "COMPLETE"]
    outcome = dict(totalVisits=len(expected), previousVisits=len(a), newVisits=len(b), spatialVisitsPending=sorted(spatial),
                   previousFLC=sum(r["file"] is not None for r in earlier),
                   newFLC=sum(r["file"] is not None for r in later),
                   newMissingAssociations=[r["observation"] for r in later if r["state"] == "NO_PUBLIC_FLC"],
                   newOutcomeByChip=dict(Counter(f'{r.get("chip","unknown")}/{r["state"]}' for r in later)),
                   tripletsByDetector=dict(Counter(str(r["chip"]) for r in accepted)),
                   newQualifiedUVIS1Visits=sorted({r["visit"] for r in accepted if r["chip"] == 1}),
                   newQualifiedVisits=new["qualifiedVisits"], scientificClosures=0, nativeExecutions=0)
    raw = (json.dumps(outcome,sort_keys=True,indent=2)+"\n").encode()
    output = Path(sys.argv[2])
    with output.open("xb") as file:
        file.write(raw)
    print(raw.decode())


if __name__ == "__main__":
    main()



