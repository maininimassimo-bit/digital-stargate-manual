from hashlib import file_digest
import json
import math
from pathlib import Path
from runpy import run_path
import sys,warnings

def sha(p):
    with p.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()

def main():
    root,base,earlier,dep,out=map(Path,sys.argv[1:])
    sys.path.insert(0,str(dep))
    from astropy.io import fits
    from astropy.wcs import WCS,FITSFixedWarning
    import numpy as np
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    a=run_path(str(root/"analizza.py"))
    episode=json.loads((root/"protocollo.json").read_bytes())
    if sha(earlier/"analizza.py")!=episode["pins"]["repeatMeasurement"]:
        raise ValueError("Repeat code pin")
    repeat=run_path(str(earlier/"analizza.py"))
    rule=a["record"](earlier/"protocollo.json",episode["repeatParametersSha256"])
    initial=a["record"](base/"acquisizione.json",episode["anchorAcquisitionSha256"])
    analysis=root/"riscontro.json"
    if sha(analysis)!=sha(root/"replay.json"):
        raise ValueError("Three-band replay differs")
    reports=json.loads(analysis.read_bytes())
    captures={
        "base":{r["observation"]:r["entries"][0]["sha256"] for r in initial["records"]},
        "prior":a["entries"](a["record"](earlier/"acquisizione.json",episode["existingRepeatAcquisitionSha256"])),
        "new":a["entries"](a["record"](root/"acquisizione.json",reports["acquisitionSha256"])),
    }
    if reports["protocolSha256"]!=sha(root/"protocollo.json"):
        raise ValueError("Report protocol differs")
    names={1:"SUPPORTED",0:"ABSENT_WITH_SENSITIVITY",-1:"INDETERMINATE",-2:"OUTSIDE"}
    candidates=[]
    for cohort in reports["fields"]:
        target=cohort["target"]
        for chip in cohort["chips"]:
            for r in chip["rows"]:
                tests={}
                for band, ids in cohort["observationIds"].items():
                    def img(obs,folder,tag):
                        return a["load"](folder/"source"/f"{obs}_flc.fits",captures[tag][obs],obs,target,band,(np,fits,WCS))[1][chip["chip"]]
                    anchor=img(ids[0],base,"base")
                    pos=np.array([r["peakPixels"][band]],dtype=float)
                    s,h=repeat["check"](np,anchor,pos,np.zeros(1),rule)
                    world=np.stack(anchor[3].pixel_to_world_values(*pos.T),axis=1)
                    status=[]
                    for obs in ids[1:]:
                        other=img(obs,earlier,"prior") if band=="F606W" else img(obs,root,"new")
                        projected=repeat["coords_in"](np,other,world)
                        q,m=repeat["check"](np,other,projected,h,rule)
                        status.append(dict(obs=obs,status=names[int(q[0])],maxNetElectron=float(m[0]) if math.isfinite(m[0]) else None))
                    tests[band]=dict(anchor=ids[0],anchorStatus=names[int(s[0])],anchorElectron=float(h[0]),repeat=status)
                candidates.append(dict(target=target,chip=chip["chip"],referencePeak=r["referencePeak"],bands=tests))
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(dict(reportSha256=sha(analysis),postHoc=True,scientificClosures=0,candidates=candidates),
                  f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")
if __name__=="__main__":
    main()

