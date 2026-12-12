"""Measure the first-frame row anomaly after the controlled F06 intake passes."""
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT=Path(__file__).parent.parent
MODULES={
    "binding":("BKL051-F06-telemetria-header-XISF-20261204/incrocia.py",
               "1b133f44afd2d62032549ac08095c01637939ac4f5d02753797b1b7f79bb9d4af"),
    "pixel":("BKL051-F06-lettura-pixel-controllata-20261204/misura.py",
             "71ba4180b6d936e15fc166b017b9307fbf16fb22a52c5b75029e5d6d464dd935"),
    "historical":("BKL051-F06-dark-struttura-righe-M51-20261204/verifica.py",
                  "a531414c2d6732d39c4b9777bf3fa30d62f53a1e83481a68d8e346d65077a28c"),
}


def need(ok,message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def load(name):
    leaf,pin=MODULES[name]
    path=ROOT/leaf
    data=path.read_bytes()
    need(digest(data)==pin,"F06_PROFILE_COMPONENT_PIN")
    scope={"__file__":str(path),"__name__":"f06_controlled_profile_dependency"}
    exec(compile(data,str(path),"exec"),scope)
    return scope


def measure_block(frames,template,np,measurement):
    need(len(frames)==5 and all(f.ndim==2 and f.shape==frames[0].shape for f in frames)
         and template.ndim==1 and len(template)==frames[0].shape[0] and np.isfinite(template).all()
         and np.linalg.norm(template)>0,"F06_PROFILE_INPUT")
    baseline=np.median(np.stack(frames[1:]),axis=0)
    first=frames[0].astype(np.float64)-baseline
    controls=[frames[i].astype(np.float64)-frames[j] for i,j in ((1,2),(3,4))]
    need(all(np.var(image)>0 for image in (first,*controls)),"F06_PROFILE_VARIANCE")
    return dict(firstMinusLaterMedian=measurement(first,template,np),
                disjointLaterPairDifferences=[measurement(image,template,np) for image in controls])


def effect(sets,np):
    result=[]
    for session,entries in sets.items():
        groups={}
        for design,amplitude,gap in entries:
            if "gap" in design:
                groups.setdefault((design["gap"],design["durationChange"],design["targetDuration"]),[]).append(amplitude)
            else:
                groups.setdefault((design["arm"],design["duration"]),[]).append((amplitude,gap))
        def center(*key):
            values=groups[key]
            need(len(values)==2,"F06_PROFILE_FACTOR_CELL")
            return float(np.median(values))
        durations=("D1","D2")
        idle=("short","long")
        change=("stay","switch")
        switch=[dict(gap=gap,duration=dur,value=center(gap,"switch",dur)-center(gap,"stay",dur))
                for gap in idle for dur in durations]
        pauses=[dict(change=arm,duration=dur,value=center("long",arm,dur)-center("short",arm,dur))
                for arm in change for dur in durations]
        reconnect=[]
        for duration in durations:
            a,b=(groups[(arm,duration)] for arm in ("reconnect","remain_connected"))
            need(len(a)==len(b)==1,"F06_PROFILE_CONNECTION_CELL")
            reconnect.append(dict(duration=duration,value=a[0][0]-b[0][0],
                                  observedGapDifferenceMs=a[0][1]-b[0][1]))
        result.append(dict(session=session,durationSwitchMatched=switch,idleMatched=pauses,
                           reconnectObservedTiming=reconnect))
    return result


def run(design_path,plan_path,telemetry_path,originals):
    import numpy as np
    binder,pixels,historical=(load(key) for key in ("binding","pixel","historical"))
    raw_design,raw_plan,raw_telemetry=(path.read_bytes() for path in (design_path,plan_path,telemetry_path))
    outcome=binder["run"](design_path,plan_path,telemetry_path,originals)
    need((raw_design,raw_plan,raw_telemetry)==tuple(path.read_bytes() for path in (design_path,plan_path,telemetry_path)),
         "F06_PROFILE_INPUTS_CHANGED")
    need(outcome["frames"]==outcome["checkedHeaders"]==240,"F06_PROFILE_ROSTER")
    plan=json.loads(raw_plan)
    design=json.loads(raw_design)["prospectiveDesign"]
    sessions=json.loads(raw_telemetry)
    intake=binder["module"](binder["INTAKE"],binder["INTAKE_PIN"])
    roster=intake["census"](plan,design)
    template=historical["get_bias_profile"](Path("NUL"))
    template_hash=digest(template.astype("<f8").tobytes())
    root=originals.resolve(strict=True)
    records,contrasts=[],{}
    for session in sessions:
        label=session["session"]
        contrasts[label]=[]
        for block in session["blocks"]:
            frames=[]
            payloads=[]
            for row in block["frames"]:
                path=root/row["name"]
                metadata=pixels["metadata"](path.lstat())
                record=dict(relative=row["name"],fileSha256=row["sha256"],headerSha256=row["headerSha256"])
                data,pin=pixels["raw_pixels"](root,record,"DARK",metadata,np)
                frames.append(data)
                payloads.append(pin)
            result=measure_block(frames,template,np,historical["measure"])
            gap=block["frames"][0]["startMs"]-block["prior"]["endMs"]
            matched=result["firstMinusLaterMedian"]["matchedBiasProfileAmplitude"]
            contrasts[label].append((roster[block["id"]],matched,gap))
            records.append(dict(block=block["id"],observedGapMs=gap,payloadSha256=payloads,**result))
    return dict(schema="BKL051_F06_CONTROLLED_FIRST_FRAME_PIXEL_ANALYSIS_V1",
                calibrationSource="CAL-074 minus CAL-075 centered row profile",
                templateSha256=template_hash,headerAndLog=outcome,blocks=records,
                sessionContrasts=effect(contrasts,np),causalRuleQualified=False,
                scientificClosures=0,nativeExecutions=0)


if __name__=="__main__":
    runtime,design,plan,telemetry,images,out=map(Path,sys.argv[1:])
    sys.path.insert(0,str(runtime))
    value=run(design,plan,telemetry,images)
    with out.open("x", encoding="utf-8",newline="\n") as report:
        json.dump(value,report,sort_keys=True,allow_nan=False,indent=2)
        report.write("\n")