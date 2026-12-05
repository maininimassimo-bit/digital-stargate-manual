from hashlib import sha256
import json
from pathlib import Path
import statistics
import sys

ROOT=Path(__file__).parent
PRIOR=Path("O:/BKL046-DECam-fotometria-raw-v312")

def pinned(path,pin):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path}")
    return data

def rawjson(report):
    return (json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()

plan=json.loads(pinned(ROOT/"protocollo.json","2e04ca3ca0e7685145e5e927246618eb3600dcbbd289c7a33e579393110efd22"))
baseline=pinned(PRIOR/"riscontro.json",plan["resultSha256"])
source=PRIOR/"calcola.py"
code=pinned(source,plan["runnerSha256"]).decode()
definitions,marker,work=code.partition("\nmaster_path=")
if not marker:
    raise ValueError("Pinned work boundary is missing")
body,marker,_=work.partition("\nwith (ROOT / sys.argv")
if not marker:
    raise ValueError("Pinned output boundary is missing")
needle="out[idx]=signal-np.median(overscan,axis=1)[:,None]"
if definitions.count(needle)!=1:
    raise ValueError("Overscan method boundary is missing")
definitions=definitions.replace(needle,"out[idx]=signal-estimator(overscan,bias_section[1],data_section[1],np)")
prepare=compile(definitions,str(source),"exec")
runner=compile("master_path="+body,str(source),"exec")

def settings(name):
    def estimator(data,bias,active,np):
        if name=="amplifier_global":
            return float(np.median(data))
        if name=="median_filtered_65":
            by_row=np.median(data,axis=1)
            padded=np.pad(by_row,32,mode="edge")
            return np.median(np.lib.stride_tricks.sliding_window_view(padded,65),axis=1)[:,None]
        if name in ("row_near","row_far"):
            half=data.shape[1]//2
            left=bias.stop<=active.start
            right=bias.start>=active.stop
            if left==right or not half:
                raise ValueError("Bias/data sections overlap")
            use_last=(left if name=="row_near" else right)
            data=data[:,-half:] if use_last else data[:,:half]
        elif name!="row_full":
            raise ValueError(name)
        return np.median(data,axis=1)[:,None]
    return estimator

original=json.loads(baseline)
estimates={}
for name in plan["estimators"]:
    ctx={"__file__":str(source),"__name__":"pinned_replay","estimator":settings(name)}
    exec(prepare,ctx)
    exec(runner,ctx)
    out=ctx["report"]
    if name=="row_full" and rawjson(out)!=baseline:
        raise ValueError("v312 baseline not exact")
    changes={}
    for arm in ("overscanOnly","overscanAndMaster"):
        paired=[abs(row[arm]/original["measurements"][visit][sid][arm]-1)
                for visit,v in out["measurements"].items() for sid,row in v.items() if row["status"]=="OK"]
        changes[arm]={"count":len(paired),"medianAbsoluteFraction":statistics.median(paired) if paired else None,
                      "maxAbsoluteFraction":max(paired) if paired else None}
    estimates[name]={"pairedFluxChanges":changes,"measurementReport":out}
result={"schema":plan["schema"], "v312ExactReplay":True,"estimators":estimates,
        "historicalMasterBiasAcquired":False,"scientificClosures":0}
with (ROOT / sys.argv[1]).open("xb") as out:
    out.write(rawjson(result))
