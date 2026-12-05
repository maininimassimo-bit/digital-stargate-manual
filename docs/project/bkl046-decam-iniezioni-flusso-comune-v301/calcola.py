from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import statistics
import sys

ROOT=Path(__file__).parent
PREVIOUS=Path("O:/BKL046-DECam-M83-iniezioni-v300")

def pinned(path,pin):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path}")
    return data

plan=json.loads(pinned(ROOT/"protocollo.json","a45d80967d184499743fedf657b85b707df6de3cd0aa9a3d64a205e06d97b4af"))
baseline=json.loads(pinned(PREVIOUS/"riscontro.json",plan["baselineSha256"]))
code_path=PREVIOUS/"calcola.py"
code=pinned(code_path,plan["runnerSha256"]).decode().split("\nfields={}",1)
if len(code)!=2:
    raise ValueError("Pinned helper boundary missing")
scope={"__file__":str(code_path),"__name__":"pinned_helpers"}
exec(compile(code[0],str(code_path),"exec"),scope)
np=scope["np"]
images,centers=scope["images"],scope["centers"]
inject,describe,contrast=scope["inject"],scope["describe"],scope["contrast_drift"]
fwhms,offsets,models=scope["fwhms"],scope["offsets"],scope["models"]
grid=plan["fluxGridDetectorUnits"]

fields={}
for field,obj in centers["fields"].items():
    coords=obj["measurements"]
    stars=sorted(next(iter(coords.values())))
    prior=baseline["fields"][field]
    all_levels={str(level):{str(w):{f"{dx},{dy}":{} for dx,dy in offsets} for w in fwhms} for level in grid}
    exposure_metadata={}
    verified=0
    for visit,objects in coords.items():
        with images["opened"](visit,"sci") as sci,images["opened"](visit,"dq") as dq:
            if sci[0].header["EXPNUM"]!=dq[0].header["EXPNUM"]:
                raise ValueError("SCI/DQ mismatch")
            chip=sci["S12"]
            image,quality=chip.data,dq["S12"].data
            sat=min(chip.header[k] for k in ("SATURATA","SATURATB"))
            exposure_metadata[visit]={"expSeconds":sci[0].header.get("EXPTIME"),"bunit":chip.header.get("BUNIT")}
            for w in fwhms:
                for dx,dy in offsets:
                    offset=f"{dx},{dy}"
                    for lev in grid:
                        all_levels[str(lev)][str(w)][offset][visit]={}
                    for sid in stars:
                        xy=np.array(objects[sid]["gaiaCenter"])+[dx,dy]
                        known=inject(image,quality,xy,prior["inputApertureFlux"][sid],w,sat)
                        if known!=prior["injections"][str(w)][offset][visit][sid]:
                            raise ValueError("v300 artificial star differs")
                        verified+=1
                        for lev in grid:
                            all_levels[str(lev)][str(w)][offset][visit][sid]=inject(image,quality,xy,lev,w,sat)
    results={}
    for level, by_profile in all_levels.items():
        metrics={}
        for w,groups in by_profile.items():
            stamps=[s for by_visit in groups.values() for visit in by_visit.values() for s in visit.values()]
            by_model={}
            for name in models:
                d=[x for r in groups.values() for x in contrast(r,name)]
                by_model[name]={"recovery":describe([s["ratios"][name] for s in stamps if s["status"]=="OK"]),
                                "visitDoubleDiffCount":len(d),"maxVisitDoubleDiffMag":max(d) if d else None,
                                "medianVisitDoubleDiffMag":statistics.median(d) if d else None}
            metrics[w]={"status":dict(Counter(s["status"] for s in stamps)),"models":by_model}
        results[level]=metrics
    fields[field]={"baselineInjectionsVerified":verified,"exposures":exposure_metadata,"summary":results,"injections":all_levels}
report={"schema":plan["schema"],"fields":fields,"scientificClosures":0}
with Path(sys.argv[1]).open("x", encoding="utf-8", newline="\n") as out:
    out.write(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n")
