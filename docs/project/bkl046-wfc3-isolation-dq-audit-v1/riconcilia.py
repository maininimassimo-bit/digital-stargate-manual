from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys

VETO = "NEIGHBOR_IN_ISOLATION_RADIUS"

def read(root,name):
    raw=(root/name).read_bytes()
    return raw,json.loads(raw)

def digest(raw):
    return sha256(raw).hexdigest()

def need(ok, message):
    if not ok:
        raise ValueError(message)

def strip_audit(fields):
    normalized=deepcopy(fields)
    for field in normalized:
        for chip in field["chips"]:
            chip.pop("neighborAudit")
    return normalized

def compare(root, cohort, spec, protocol_pin):
    raw, baseline=read(root,f"{cohort}-congelato.json")
    need(digest(raw)==spec["baselineSha256"],f"{cohort}: baseline fingerprint")
    left_bytes, strict=read(root,f"{cohort}-strict.json")
    right_bytes, diagnostic=read(root,f"{cohort}-pure_cosmic.json")
    need(strict["mode"]=="strict" and diagnostic["mode"]=="pure_cosmic",f"{cohort}: mode")
    for result in (strict,diagnostic):
        need(result["diagnosticSha256"]==protocol_pin and result["acquisitionSha256"]==spec["acquisitionSha256"],
             f"{cohort}: result binding")
        need(result["programSha256"]==digest((root/f"{cohort}-diagnosi.py").read_bytes()),f"{cohort}: executable binding")
        need(result["scientificClosures"]==0 and result["nativeExecutions"]==0, f"{cohort}: scope")
    need(strip_audit(strict["fields"])==baseline["fields"],f"{cohort}: strict scientific output differs")
    summaries=[]
    for a,b in zip(strict["fields"],diagnostic["fields"],strict=True):
        need((a["target"], a["visit"], a["state"])==(b["target"],b["visit"],b["state"]), f"{cohort}: field identity")
        bands={}
        apertures=Counter()
        for x,y in zip(a["chips"],b["chips"],strict=True):
            need((x["chip"],x["candidates"])==(y["chip"],y["candidates"]), f"{cohort}: chip identity")
            apertures.update(dict(candidates=x["candidates"],strictAccepted=x["qualifiedSources"],crOnlyAccepted=y["qualifiedSources"]))
            for band,counts in x["neighborAudit"].items():
                variant=Counter(y["neighborAudit"][band])
                continued=variant.pop("continuedAfterExclusion",0)
                need(variant==Counter(counts), f"{cohort}: audit classification differs")
                total=counts.get("strictVeto",0)
                any_zero=counts.get("hasUnflaggedPeak",0)
                nonzero_only=counts.get("onlyNonzeroDQ",0)
                cr_only=counts.get("pureCosmicOnly",0)
                strict_count=x["bandVetoCounts"].get(band+":"+VETO,0)
                diagnostic_count=y["bandVetoCounts"].get(band+":"+VETO,0)
                need(total==strict_count==any_zero+nonzero_only and nonzero_only>=cr_only==continued and
                     strict_count-diagnostic_count==continued, f"{cohort}: veto counts fail reconciliation")
                if not continued:
                    need({k:v for k,v in x["bandVetoCounts"].items() if k.startswith(band+":")}==
                         {k:v for k,v in y["bandVetoCounts"].items() if k.startswith(band+":")},
                         f"{cohort}: a stage changed without any exclusion")
                current=bands.setdefault(band,Counter())
                current.update(dict(strictVeto=total,withUnflaggedPeak=any_zero,onlyNonzeroDQ=nonzero_only,
                                    onlyPureCosmicDQ=cr_only,crOnlyVariantVeto=diagnostic_count))
                current.update({key:value for key,value in counts.items() if key.startswith("peaksDQ")})
        summaries.append(dict(target=a["target"],visit=a["visit"],bands=bands,totals=apertures))
    return dict(strictResultsSha256=digest(left_bytes),diagnosticResultsSha256=digest(right_bytes),
                baselineMatched=True,fields=summaries)

def main():
    root,out=map(Path,sys.argv[1:])
    raw,spec=read(root,"protocollo.json")
    pin=digest(raw)
    cohorts={name:compare(root,name,s,pin) for name,s in spec["cohorts"].items()}
    report=dict(protocolSha256=pin,cohorts=cohorts,scientificClosures=0,nativeExecutions=0)
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(report,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")

if __name__=="__main__":
    main()

