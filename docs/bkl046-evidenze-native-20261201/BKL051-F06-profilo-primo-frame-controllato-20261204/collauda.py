from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

here=Path(__file__).parent
sys.path.insert(0,sys.argv[1])
import numpy as np
profile=runpy.run_path(str(here/"misura.py"))
source=profile["load"]("historical")
template=source["get_bias_profile"](Path("NUL"))
assert template.shape==(2160,)
template_hash=sha256(template.astype("<f8").tobytes()).hexdigest()
raw=(here.parent/"BKL051-F06-confondimento-ordine-pausa-20261204/riscontro.json").read_bytes()
assert sha256(raw).hexdigest()=="e046eb411d3043e5d2ce1a5f615fbe6eff52e8d4eee00199ae06976555021333"
design=json.loads(raw)["prospectiveDesign"]
t=template[:256].copy()
t-=t.mean()
t*=10/t.std()
rng=np.random.default_rng(8151)
sets={1:[],2:[]}
fits=[]
for item in design["connectedBlocks"]+design["connectionControls"]:
    value=0.
    if "gap" in item:
        if item["gap"]=="long":
            value+=0.52
        if item["durationChange"]=="switch":
            value+=0.24
    elif item["arm"]=="reconnect":
        value=0.75
    frames=[(1600+rng.normal(0,1.4,size=(256,256))).round().astype("uint16") for _ in range(5)]
    frames[0]=(frames[0].astype(float)+value*t[:,None]).round().astype("uint16")
    measured=profile["measure_block"](frames,t,np,source["measure"])
    estimate=measured["firstMinusLaterMedian"]["matchedBiasProfileAmplitude"]
    fits.append(abs(estimate-value))
    sets[item["session"]].append((item,estimate,5000 if item.get("gap")=="short" else 20000))
for by_session in profile["effect"](sets,np):
    for key,expected in (("durationSwitchMatched",0.24),("idleMatched",0.52),("reconnectObservedTiming",0.75)):
        assert all(abs(entry["value"]-expected)<0.02 for entry in by_session[key]), (key,by_session)
assert max(fits)<0.02
assert len(fits)==40
with Path(sys.argv[2]).open("x",encoding="utf-8",newline="\n") as out:
    json.dump(dict(schema="BKL051_F06_CONTROLLED_FIRST_FRAME_PIXEL_TEST_V1",blocks=40,
                   historicalTemplateReadFromOriginalBias=True,templateSha256=template_hash,
                   syntheticContrastErrorsBelow=0.02,syntheticOnlyForNewDesign=True,
                   scientificClosures=0,nativeExecutions=0),
              out,sort_keys=True,indent=2)
    out.write("\n")