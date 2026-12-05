from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


root, runtime, output = map(Path, sys.argv[1:])
sys.path.insert(0,str(runtime))
import numpy as np


tool = runpy.run_path(str(Path(__file__).with_name("misura.py")))
weights, profile = tool["modules"](root)
roster, selection, core = weights["load"](root)
historical = profile["load"]("historical")
template = historical["get_bias_profile"](Path("NUL"))[:256].copy()
template -= template.mean()
template *= 10/template.std()
rng = np.random.default_rng(8151)
effects = {cell:(0.36 if cell[0]=="long" else 0)+(0.2 if cell[1]=="switch" else 0)
                +(0.11 if cell[2]=="D2" else 0) for cell in core["CELLS"]}
data, parameters, associations = [], {}, []
for number in (1,2):
    entries = [slot for slot in roster if slot["session"] == str(number)]
    cells = dict(weights["connected"](roster, number))
    blocks = []
    for index in range(28):
        slots = entries[6*index:6*index+6]
        block_id = slots[0]["blockId"]
        target = slots[1]
        physical_gap = 4000 if target["connectionArm"] == "reconnect" else 4200
        start = index*20000+1000
        wanted = effects[cells[block_id]] if index < 24 else (0.75 if target["connectionArm"]=="reconnect" else 0)
        frames = []
        for offset, slot in enumerate(slots):
            name = slot["expectedLeaf"]
            file_pin = sha256(name.encode()).hexdigest()
            hdr_pin = sha256(("header:"+name).encode()).hexdigest()
            before = start if offset == 0 else start+1000+physical_gap+(offset-1)*1000
            frames.append({"name":name,"sha256":file_pin,"headerSha256":hdr_pin,
                           "startMs":before,"endMs":before+1000})
            parameters[name] = wanted if offset == 1 else 0
            associations.append((number,6*index+offset+1,name,file_pin))
        blocks.append({"id":block_id,"prior":frames[0],"frames":frames[1:]})
    data.append({"session":number,"blocks":blocks})


def encode(doc):
    return json.dumps(doc,sort_keys=True,separators=(",",":")).encode()


raw = encode(data)
receipt = {"schema":"BKL051_F06_TRIGGER_PHYSICAL_LIMITS_REVIEW_336_V1",
           "checkedPhysicalDurations":336,"checkedPhysicalPauses":56,"checkedCalibrationOpticalDurations":24,
           "syntheticFixture":True,"evidence":{"checkedRawTriggerEvents":336,"checkedXisfStreams":336,
           "rosterSha256":weights["ROSTER_PIN"],"telemetrySha256":sha256(raw).hexdigest(),
           "associationsSha256":sha256(encode(sorted(associations))).hexdigest()}}


def reject(label, expected, mutate):
    changed, packets = deepcopy(receipt), deepcopy(data)
    mutate(changed,packets)
    encoded = encode(packets)
    if label!="unbound":
        changed["evidence"]["telemetrySha256"] = sha256(encoded).hexdigest()
    try:
        tool["bind"](changed,encoded,roster,weights["ROSTER_PIN"],synthetic=(label!="synthetic_on_real_path"))
    except ValueError as exc:
        assert str(exc) == expected
        return label
    raise AssertionError(f"Accepted {label}")


negative = [
    reject("unbound","F06_PIXEL_RECEIPT_BINDING",
           lambda r,p:p[0]["blocks"][0]["prior"].update(endMs=999)),
    reject("removed_block","F06_PIXEL_BLOCK_ORDER",lambda r,p:p[0]["blocks"].pop(20)),
    reject("changed_original","F06_PIXEL_ORIGINAL_ASSOCIATION",
           lambda r,p:p[0]["blocks"][20]["frames"][0].update(name="other.xisf")),
    reject("synthetic_on_real_path","F06_PIXEL_SYNTHETIC_RECEIPT",lambda r,p:None),
]

def image(row):
    values = (1600+rng.normal(0,1.4,size=(256,256))+parameters[row["name"]]*template[:,None])
    result = values.round().astype(np.uint16)
    return result,sha256(result.astype("<u2").tobytes()).hexdigest()


jobs = tool["bind"](receipt,raw,roster,weights["ROSTER_PIN"],synthetic=True)
outcome = tool["estimate"](jobs,image,template,profile,historical["measure"],
                           weights,roster,selection,core,np)
errors = []
reconnection_errors = []
for item in outcome["sessions"]:
    for model in item["connectedModels"]:
        for label,lo,hi in core["cells"]():
            field = "/".join(map(str,label))
            errors.append(abs(model["contrasts"][field]["estimate"]-(effects[hi]-effects[lo])))
    for pair in item["reconnectionControls"]:
        assert pair["observedGapDifferenceMs"] == -200
        reconnection_errors.append(abs(pair["estimate"]-0.75))
assert max(errors)<0.035 and max(reconnection_errors)<0.02 and len(outcome["blocks"])==56
report = {"synthetic":True,"blocks":len(outcome["blocks"]),"connectedContrasts":len(errors),
          "reconnectionContrasts":len(reconnection_errors),"largestConnectedError":max(errors),
          "largestReconnectionError":max(reconnection_errors),"rejected":negative,
          "historicalRowProfileSha256":sha256(template.astype("<f8").tobytes()).hexdigest(),
          "physicalEvidenceAccepted":False,"scientificClosure":False}
with output.open("x",encoding="utf-8",newline="\n") as out:
    print(json.dumps(report,indent=2,sort_keys=True),file=out)
