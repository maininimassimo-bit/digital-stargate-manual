from pathlib import Path
import json
import sys
p=Path(__file__).with_name("calcola.py")
code=p.read_text(encoding="utf-8-sig").split("\nplan=json.loads",1)[0]
scope={"__file__":str(p),"__name__":"fixture"}
exec(compile(code,str(p),"exec"),scope)
np=scope["np"]
rng=np.random.default_rng(461310)
truth=[4,3,True,False]
active=rng.normal(size=(553,317))
flipped=active[:,::-1]
flat=11+1.24*flipped[3:3+545,4:4+309]
regions=[[(25,20),(25,160)],[(310,20),(310,160)]]
rank,lap,normal=scope["rank"],scope["lap"],scope["normalized"]
def classify(src):
    z=lap(src)
    patterns=[[normal(z[y:y+128,x:x+128]) for y,x in patches] for patches in regions]
    _,top=rank(active,(8,8),regions,patterns)
    return [{"placement":[r["best"][k] for k in ("dx","dy","flipX","flipY")],
             "score":r["best"]["scoreByBand"][i],"margin":r["margin"]} for i,r in enumerate(top)]
same=classify(flat)
different=classify(rng.normal(size=flat.shape))
if not all(r["placement"]==truth and r["score"]>.99 and r["margin"]>.04 for r in same):
    raise ValueError("Positive control failure")
if any(r["score"]>=.15 for r in different):
    raise ValueError("Negative control failure")
result={"plantedPlacement":truth,"positive":same,"uncorrelatedNegative":different,"syntheticControlsOnly":True}
with Path(sys.argv[1]).open("x", encoding="utf-8", newline="\n") as out:
    out.write(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n")
