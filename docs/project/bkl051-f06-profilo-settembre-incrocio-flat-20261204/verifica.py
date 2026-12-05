"""Use dark-only row templates to evaluate September flats in the same archive."""
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import sys

runtime, scipy_site, out = map(Path, sys.argv[1:])
work = Path(__file__).parent.parent
dark_script = work/"BKL051-F06-profilo-settembre-gruppo-riservato-20261204"/"verifica.py"
flat_script = work/"BKL051-F06-ripetizione-stagionale-M51-20261204"/"verifica.py"
pins = {
    "darkCode":"4f9ca548413edf94569b396a037c64356b4e03e454a144554893fa06b387652e",
    "flatCode":"93936ad2f67ca980fae1c35b19f730bc760995dce51bf8b6d5d118c6f001ca3d",
    "flatReport":"e15b4d1172ab3b539df3cfbbf0ea9acfefe8b61fa1f0f3d49f2986e009b56fa8",
}

def read(path,key):
    raw = path.read_bytes()
    if sha256(raw).hexdigest()!=pins[key]:
        raise ValueError(f"Different pinned original: {key}")
    return raw

src = read(dark_script,"darkCode").decode("utf-8-sig")
prefix, marker, _ = src.partition("\nmodes = {}")
if not marker:
    raise ValueError("Pinned dark extraction boundary differs")
argv = sys.argv
sys.argv = [str(dark_script),str(runtime),str(out)]
dark = {"__file__":str(dark_script),"__name__":"ds_dark_profile"}
exec(compile(prefix,str(dark_script),"exec"),dark)
np = dark["np"]
sys.path.insert(0,str(scipy_site))
from scipy.fft import dct

src = read(flat_script,"flatCode").decode("utf-8-sig")
report = json.loads(read(flat_script.with_name("riscontro.json"),"flatReport"))
flats = {}
for old, new in [
    ('        late_pairs=[]','        selected=[]\n        late_pairs=[]'),
    ('                data.append(image)','                selected.append((row,image))\n                data.append(image)'),
    ('        comparisons={}','        save_flats(b["filter"],selected)\n        continue\n        comparisons={}'),
]:
    if src.count(old)!=1:
        raise ValueError("Pinned flat reader adaptation differs")
    src=src.replace(old,new)
start=src.index('    data=dict(schema=')
src=src[:start]

def save_flats(label, selected):
    if label in flats or len(selected)!=4:
        raise ValueError("Repeated or incomplete original flat group")
    ordered=sorted(selected,key=lambda item:datetime.fromisoformat(item[0]["dateObs"]))
    flats[label]=ordered

scope={"__file__":str(flat_script),"__name__":"ds_flat_profile","save_flats":save_flats}
sys.argv=[str(flat_script),str(out)]
exec(compile(src,str(flat_script),"exec"),scope)
scope["main"]()
sys.argv=argv

dark_groups = {row["filter"]:row["profiles"][0] for row in dark["observed"]}
if set(flats)!=set(dark_groups) or len(flats)!=4:
    raise ValueError("Wrong set of filters")
def profile(image):
    row = image.mean(axis=1)[64:-64]
    return row - row.mean()

length = len(profile(next(iter(flats.values()))[0][1]))
freq=np.arange(length)
long=(freq>0)&(freq<=2*length/256)
short=freq>2*length/256
records=[]
for label, samples in sorted(flats.items()):
    target = np.mean([value[64:-64] for name,value in dark_groups.items() if name!=label],axis=0)
    target -= target.mean()
    ctarget = dct(target,type=2,norm="ortho")
    if len(samples) != 4:
        raise ValueError("Wrong flat count")
    for row, image in samples:
        if report["lateFiles"][row["inputRef"]]!=row["sha256"] or image.shape!=(2160,2752):
            raise ValueError("Pinned flat identity or layout differs")
    images=np.asarray([img for _,img in samples],dtype=float)
    means=images[:,64:-64,64:-64].mean(axis=(1,2))
    normalized=images*(np.median(means)/means)[:,None,None]
    projections={}
    for key, selected in (("originalAdu",images),("commonInteriorMeanAdu",normalized)):
        results=[]
        for i, sample in enumerate(selected):
            difference=sample-np.median(np.delete(selected,i,axis=0),axis=0)
            vector=dct(profile(difference),type=2,norm="ortho")
            result={}
            for tag, mask in (("all",freq>0),("atLeast256Rows",long),("under256Rows",short)):
                t,v = ctarget[mask],vector[mask]
                result[tag]=dict(projection=float((v@t)/(t@t)),
                                 correlation=float((v@t)/(np.linalg.norm(v)*np.linalg.norm(t))))
            results.append(result)
        projections[key]=results
    entries=[dict(ref=row["inputRef"],dateObs=row["dateObs"],sha256=row["sha256"],interiorMeanAdu=float(mean))
             for (row,_), mean in zip(samples,means,strict=True)]
    records.append(dict(filter=label,flats=entries,projections=projections))
if len({row["sha256"] for entry in records for row in entry["flats"]})!=16:
    raise ValueError("Repeated flat digest")
result=dict(schema="BKL051_F06_SEPTEMBER_FLAT_DARK_ROW_TRANSFER_V1",pins=pins,records=records,
            darkTraining="first dark minus others, three other filter groups only",
            sameCameraSerialAttested=False, monitorAttested=False, productTransferQualified=False,
            calibrationMasterWritten=False,nativeExecutions=0,scientificClosures=0)
with out.open("x",encoding="utf-8",newline="\n") as f:
    print(json.dumps(result,indent=2,sort_keys=True,allow_nan=False),file=f)
