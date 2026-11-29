from collections import Counter
import json,sys,warnings
from pathlib import Path
from runpy import run_path

def main():
    root,cohort,dep,out=map(Path,sys.argv[1:])
    sys.path.insert(0,str(dep))
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import WCS,FITSFixedWarning
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    subject=run_path(str(root/"analizza.py"))
    pins=json.loads(subject["pin"](root/"acquisizione.json","acquisition").read_bytes())
    setting=json.loads(subject["pin"](cohort/"protocollo.json","cohortProtocol").read_bytes())
    helper=run_path(str(subject["pin"](cohort/"misura.py","cohortCode")))
    pam_path=cohort/"UVIS2wfc3_map.fits"
    if subject["sha"](pam_path)!=setting["pam"]["2"]:
        raise ValueError("PAM fingerprint differs")
    pam=fits.getdata(pam_path)
    frames={r["file"]:subject["load"](root/"source"/r["file"],r,pam,fits,WCS)[1]
            for r in pins["records"]}
    p=json.loads((root/"protocollo.json").read_bytes())
    baseline=json.loads((root/"riscontro.json").read_bytes())
    if baseline["protocolSha256"]!=subject["sha"](root/"protocollo.json"):
        raise ValueError("Report binding differs")
    name=p["anchor"]
    anchor=frames[name]
    m=setting["edgeMargin"]
    seeds=helper["peaks"](np,anchor[0],setting["localMaxSignalElectron"],m)
    world=anchor[3].pixel_to_world_values(*seeds.T)
    mapped={n:np.stack(frame[3].world_to_pixel_values(*world),axis=1) for n,frame in frames.items()}
    valid=np.logical_and.reduce([subject["cover"](np,mapped[n],frame[0].shape,m) for n,frame in frames.items()])
    if int(valid.sum())!=baseline["seedsInCommonFootprint"]:
        raise ValueError("Common support replay differs")
    core=Counter()
    peaks=Counter()
    bits=Counter()
    positions=Counter()
    verified=Counter()
    data,err,dq,wcs,area=anchor
    for seed in mapped[name][valid]:
        _,status=helper["measure"](np,data,err,dq,area,seed,setting)
        verified[status]+=1
        if status!="CORE_DQ":
            continue
        x,y=np.rint(seed).astype(int)
        dy,dx=np.unravel_index(np.argmax(data[y-4:y+5,x-4:x+5]),(9,9))
        px,py=x+dx-4,y+dy-4
        flags=dq[py-3:py+4,px-3:px+4]
        mask=int(np.bitwise_or.reduce(flags.ravel()))
        peak=int(dq[py,px])
        core[str(mask)]+=1
        peaks[str(peak)]+=1
        dirty=np.argwhere(flags!=0)
        positions["flagOnPeak" if peak else "flagElsewhereOnly"]+=1
        positions["exactlyOneFlaggedPixel"]+=int(len(dirty)==1)
        for exponent in range(dq.dtype.itemsize*8):
            bit=1<<exponent
            if mask&bit:
                bits[str(bit)]+=1
    if verified!=baseline["byExposure"][name]:
        raise ValueError("Anchor rejection counts differ")
    subject["freeze"](out,dict(anchor=name,boundReport=subject["sha"](root/"riscontro.json"),coreDqVetoes=sum(core.values()),
                               jointCoreMaskCounts=core,peakMaskCounts=peaks,coreBitCounts=bits,positions=positions,
                               rulesChanged=False,scientificClosures=0))
    print(json.dumps(dict(vetoes=sum(core.values()),positions=positions,bits=bits),sort_keys=True),flush=True)
if __name__=="__main__":
    main()
