"""Produce the capture manifest from the already-qualified F06 acquisition design."""
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys

out, archive = map(Path, sys.argv[1:])
pins={
    "design":("BKL051-F06-confondimento-ordine-pausa-20261204/riscontro.json",
              "e046eb411d3043e5d2ce1a5f615fbe6eff52e8d4eee00199ae06976555021333"),
    "timing":("BKL051-F06-telemetria-protocollo-20261204/verifica.py",
              "b2a69d769953746503a5002563b28552ff8ee04950d4bbac19529082ec366223"),
    "header":("BKL051-F06-telemetria-header-XISF-20261204/incrocia.py",
              "1b133f44afd2d62032549ac08095c01637939acf5d02753797b1b7f79bb9d4af"),
    "lineProfile":("BKL051-F06-profilo-primo-frame-controllato-20261204/misura.py",
              "8f951391ae0d026a402cf1983aa24e98debbbc369ab2293c0caedf723763ba37"),
    "calibration":("BKL051-F06-ingresso-calibrazione-controllata-20261204/ingresso.py",
              "f39799ea50cb488c2f60e5027a1c5856fcaa4169a6cf5a44c6b04061fa21a818"),
    "lightMonitor":("BKL051-F06-illuminazione-inviluppo-20261204/inviluppo.py",
              "b96aeae7a28ffeb3d36b1a1adacd23ea094d8f419b15de9a47d22b5c5325a8b4"),
    "regionalGain":("BKL051-F06-guadagno-ingresso-regionale-20261204/ingresso.py",
              "59405254d3c4bdf784b39710e5505d5c3100daebdbafb17abf0524a6e38c1a38"),
}
loaded={}
for key,(name,digest) in pins.items():
    raw=(archive/name).read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(f"Pin differs: {name}")
    loaded[key]=raw

design=json.loads(loaded["design"])["prospectiveDesign"]
settings={"model":"695A-M","gain":15,"offset":132,"binning":1,"setpointC":-10,"exposureToleranceMs":None}
plan={
    "status":"TEMPLATE_REQUIRES_MEASURED_SETTINGS_AND_ATTESTATION",
    "durationsMs":{"D1":None,"D2":None},
    "gapsMs":{"short":[None,None],"long":[None,None],"connection":[None,None]},
    "cameraIdentityAttestationSha256":None,"headerTimeToleranceMs":None,
    "settings":settings
}
calibration={
    "status":"TEMPLATE_REQUIRES_MEASURED_SETTINGS_AND_ATTESTATION",
    "exposureSeconds":None,"pairMaxSeparationSeconds":None,"filter":None,
    "cameraIdentityAttestationSha256":None,"maxMatchedFlatDarkSeconds":None,
    "maxPairGainRelativeSpan":None,"maxRegionalGainGap":None
}
roster=[]
for row in design["connectedBlocks"]:
    roster.append((f'{row["session"]}:connected:{row["block"]}:{row["position"]}',row,
                   row["priorDuration"],row["targetDuration"],row["gap"],"remain_connected"))
for row in design["connectionControls"]:
    roster.append((f'{row["session"]}:connection:{row["duration"]}:{row["arm"]}',row,
                   row["duration"],row["duration"],"connection",row["arm"]))

# Verify the order against the published roster implementation. Only its census is used.
scope={"__name__":"read_only_roster"}
exec(compile(loaded["timing"],pins["timing"][0],"exec"),scope)
try:
    scope["census"](plan,design)
except ValueError as exc:
    if str(exc)!="DURATION_PLAN":
        raise
else:
    raise ValueError("An unfinished plan unexpectedly passed the existing census")
validation_fixture={
    "durationsMs":{"D1":500,"D2":1000},
    "gapsMs":{"short":[100,200],"long":[300,400],"connection":[500,600]},
    "cameraIdentityAttestationSha256":"a"*64
}
existing=scope["census"](validation_fixture,design)
if list(existing)!=[r[0] for r in roster]:
    raise ValueError("Original roster order changed")

session_count=Counter()
frozen=[]
for block_id,row,prior,target,gap,connection in roster:
    session=row["session"]
    session_count[session]+=1
    if row["framesAtTarget"]!=5:
        raise ValueError("Frame census differs")
    for j in range(6):
        label=f"F06-S{session:02}-B{session_count[session]:02}-F{j:02}.xisf"
        frozen.append(dict(session=session,blockSequence=session_count[session],blockId=block_id,
                    frame=j,role="prior" if not j else "target",
                    durationLabel=target if j else prior,
                    gapLabel=gap if j==1 else "",
                    connectionArm=connection,expectedLeaf=label))
if len(frozen)!=240 or len({r["expectedLeaf"].casefold() for r in frozen})!=240 or session_count!={1:20,2:20}:
    raise ValueError("Changed file or session census")
with (out/"sequenza-240-pose.csv").open("x",encoding="utf-8",newline="") as file:
    writer=csv.DictWriter(file,list(frozen[0]),lineterminator="\n")
    writer.writeheader()
    writer.writerows(frozen)

sources={k:dict(path=n,sha256=h) for k,(n,h) in pins.items()}
result=dict(schema="BKL051_F06_OPERATIONAL_CAPTURE_PACKET_V1",pins=sources,
            blocks=40,perSessionBlocks=dict(session_count),plannedFrames=len(frozen),
            reusedExistingRoster=True,incompletePlanRejectedByExistingCensus=True,
            cameraAttestationPresent=False,measuredParametersPresent=False,
            rawFramesReceived=False,monitorLogReceived=False,nativeAdmissionRequested=False)
for name,value in (("piano-primo-fotogramma-da-completare.json",plan),
                   ("piano-trasferimento-fotonico-da-completare.json",calibration),
                   ("riscontro-pacchetto.json",result)):
    with (out/name).open("x",encoding="utf-8",newline="\n") as file:
        print(json.dumps(value,indent=2,sort_keys=True),file=file)
print(json.dumps(result))