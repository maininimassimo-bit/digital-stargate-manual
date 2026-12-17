import contextlib
import hashlib
from io import StringIO
from itertools import combinations
import json
from pathlib import Path
import runpy
import sys


def main(source, output):
    f=source/"seleziona.py"
    if hashlib.sha256(f.read_bytes()).hexdigest() != "8fad523e32a8f368c8a860102f83b5832b9992d036c0817d71999fe6e1f47f12":
        raise ValueError("pinned early selection")
    fixed=(source/"piano.json").read_bytes()
    if hashlib.sha256(fixed).hexdigest() != "a7deaa0e750fc32be56b9669380765864e2fcb066abe864efa8a23903985d5cf":
        raise ValueError("pinned prior plan")
    with contextlib.redirect_stdout(StringIO()) as stdout:
        previous=runpy.run_path(str(f))
    if json.loads(stdout.getvalue()) != json.loads(fixed):
        raise ValueError("selection replay")
    primary=(.10,.35,26)
    secondary=(.15,.45,45)
    by_year={}
    planned=[]
    for year in previous["years"]:
        def roster(group):
            return [r for r in previous[group] if r["night"].startswith(year) and
                    r["night"] not in previous["used"]]
        bright,dark=roster("bright"),roster("dark")
        out=[]
        for b in bright:
            for a,c in combinations(dark,2):
                if len({a["night"],b["night"],c["night"]}) != 3:
                    continue
                gaps=[max(r[k] for r in (a,b,c))-min(r[k] for r in (a,b,c)) for k in ("air","seeing","jd")]
                out.append((gaps,b,*sorted((a,c),key=lambda p:p["jd"])))
        def admissible(row,cut):
            return all(x<=z for x,z in zip(row[0],cut,strict=True))
        selected=[a for a in out if admissible(a,secondary)]
        for gaps,b,a,c in selected:
            planned.append(dict(year=year,bright=b,darkEarlier=a,darkLater=c,spans=gaps,
                                primary=admissible((gaps,),primary)))
        by_year[year]=dict(allTriplets=len(out),primary=sum(admissible(a,primary) for a in out),
                           exploratory=len(selected))
    plan=dict(schema="BKL046_M20_HELD_TRIPLET_PLAN_V1",allFrozenNightsExcluded=len(previous["used"]),
              primaryCaps=list(primary),exploratoryCaps=list(secondary),maxMagzpRange=.25,
              membership=planned,byYear=by_year,
              outcome="Median bright minus mean of the two dark exposures on triply common pixels. Also report the dark-dark contrast.",
              target=previous["pins"]["targetIcrsDegrees"],priorSelectionReplay=True)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(plan,f,sort_keys=True,indent=2)
        f.write("\n")


if __name__=="__main__":
    main(*(Path(x).resolve() for x in sys.argv[1:]))