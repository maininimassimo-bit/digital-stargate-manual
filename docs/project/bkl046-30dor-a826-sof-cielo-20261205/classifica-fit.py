"""Classify sky fit convergence from the recipe log independently of process exit."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

historical,pilot,output=map(Path,sys.argv[1:])
historical_stage="[MUSE.2014-08-19T08:39:12.569_sky.rblog]"
recipe=re.compile(r"\[ *(INFO|ERROR|WARNING) *\] muse_create_sky: \[tid=\d+\] (.*)")
fit_error=re.compile(r"Master sky fit failed with error code (\d+): (.+)")

def parse(path,prefix=None):
    raw=path.read_bytes()
    markers=[]
    for number,line in enumerate(raw.decode().splitlines(),1):
        if prefix is not None and not line.startswith(prefix):
            continue
        entry=recipe.search(line)
        if entry:
            level,message=entry.groups()
            markers.append((number,level,message))
    start=[n for n,_,m in markers if m=="Starting master sky fit"]
    converged=[n for n,_,m in markers if m=="Master sky fit finished successfully."]
    errors=[dict(line=n,code=int(match[1]),message=match[2])
            for n,_,m in markers if (match:=fit_error.fullmatch(m))]
    legacy=[n for n,_,m in markers if m.startswith("Loaded (merged) slice LSF params from ")]
    if errors:
        state="NOT_CONVERGED"
    elif len(start)==len(converged)==1 and start[0]<converged[0]:
        state="CONVERGED_IN_RECIPE_LOG"
    else:
        state="NO_UNAMBIGUOUS_RESULT"
    return dict(logSha256=sha256(raw).hexdigest(),state=state,
                startedLines=start,convergedLines=converged,fitErrors=errors,legacyLsfLines=legacy)

past=parse(historical,historical_stage)
case=parse(pilot)
if past["logSha256"]!="c2caec4efa2dd221b70891f1b3b0bd3e234b4c96b74d2f5f64e62d29a75a1b39":
    raise ValueError("Unexpected ESO log")
if past["state"]!="CONVERGED_IN_RECIPE_LOG" or case["state"]!="NOT_CONVERGED" or len(case["fitErrors"])!=1 or case["fitErrors"][0]["code"]!=21:
    raise ValueError("Historical/pilot contrast no longer matches pinned results")
with output.open("x",encoding="utf-8") as file:
    json.dump(dict(historical=past,pilot=case,scientificEquivalenceVerified=False),file,indent=2,sort_keys=True)
