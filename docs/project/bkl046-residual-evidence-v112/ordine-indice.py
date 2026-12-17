"""Inventory acquisition order from the pinned IGAPS index, without pixel reads."""
from collections import defaultdict
from datetime import datetime
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import re
import sys

sys.path.insert(0,sys.argv.pop(1))
from astropy.io import fits
import numpy as np

PIN="dd3dbb16d8950b2d9ef445870e05e5d2823c27e456b489a3c04aeb050a514342"
FIELD=re.compile(r"([0-9]{4})(o?)_([a-z]{3})([0-9]{4})")
COHORT="3f055e58aadc710e6749b236d0adb90ab905b18d0c15f64aec4e09ef664bc308"


def main(root,index,cohort_file):
    assert sha256(index.read_bytes()).hexdigest()==PIN
    raw=cohort_file.read_bytes()
    assert sha256(raw).hexdigest()==COHORT
    cohort=json.loads(raw)["fields"]
    used={run for field in cohort for run in field["runs"]}
    with fits.open(index,memmap=False) as hdus:
        table=hdus[1].data
        valid=(table["band"]=="r_i") & table["uni_cal"] & np.isin(table["qcgrade"],["A","A+","A++","B"])
        valid &= (table["seeing"]<=2) & (table["exptime"]>=8) & (table["exptime"]<=12)
        valid &= np.char.str_len(table["confmap"])>3
        rows=table[valid].copy()
    groups=defaultdict(lambda:defaultdict(lambda:defaultdict(dict)))
    for row in rows:
        result=FIELD.fullmatch(row["fieldid"].strip())
        if result is None:
            continue
        family,offset,month,year=result.groups()
        if year!="2003":
            continue
        try:
            date=datetime.fromisoformat(row["utstart"].strip())
        except ValueError:
            continue
        cells=groups[(family,month,date.date().isoformat())][bool(offset)][int(row["run"])]
        ccd=int(row["ccd"])
        assert ccd not in cells
        cells[ccd]=date
    counts=defaultdict(int)
    dates=defaultdict(set)
    distinct_families=defaultdict(set)
    example=[]
    controls=defaultdict(list)
    for (family,_,night),suffix in groups.items():
        for pointing in (False,True):
            complete=[(run,group) for run,group in suffix.get(pointing,{}).items() if set(group)=={1,2,3,4}]
            for (a,left),(b,right) in combinations(sorted(complete,key=lambda item:min(item[1].values())),2):
                gap=(min(right.values())-max(left.values())).total_seconds()
                if 240 <= gap <= 420 and {a,b}.isdisjoint(used):
                    controls["offsetRepeat" if pointing else "nominalRepeat"].append(
                        dict(family=family,night=night,runs=[a,b],gapSeconds=gap))
        for a,left in suffix.get(False,{}).items():
            for b,right in suffix.get(True,{}).items():
                if a==b or set(left)!={1,2,3,4} or set(right)!={1,2,3,4}:
                    continue
                later=(min(right.values())-max(left.values())).total_seconds()
                earlier=(min(left.values())-max(right.values())).total_seconds()
                if later>0:
                    order="nominalFirst"
                    gap=later
                elif earlier>0:
                    order="offsetFirst"
                    gap=earlier
                else:
                    order="overlap_or_tie"
                    gap=None
                counts[order]+=1
                dates[order].add(night)
                distinct_families[order].add(family)
                if order=="offsetFirst":
                    example.append(dict(family=family,night=night,runs=[a,b],gapSeconds=gap,
                                        sharesCurrentCohortRuns=bool({a,b}&used)))
    report=dict(indexSha256=PIN,cohortSha256=COHORT,band="r_i",year=2003,counts=dict(counts),
                nights={k:len(v) for k,v in dates.items()},
                fieldFamilies={k:len(v) for k,v in distinct_families.items()},
                offsetFirstMetadataCandidates=sorted(example,key=lambda row:(row["gapSeconds"],row["runs"])),
                samePointingDiagnosticControls={k:sorted(v,key=lambda row:(row["night"],row["runs"]))
                                                for k,v in controls.items()},
                candidateControlGapSeconds=[240,420],
                candidatesShareRunsPossible=True,pixelArraysRead=0,prospectiveSelectionFrozen=False)
    raw=(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with (root/"ordine-indice.json").open("xb") as output:
        output.write(raw)
    print(dict(counts),{k:len(v) for k,v in dates.items()})
    print({k:(len(v),len({row["night"] for row in v})) for k,v in controls.items()})


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
