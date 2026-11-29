from collections import Counter,defaultdict
from pathlib import Path
from runpy import run_path
import csv,io,json,sys,warnings

def main():
    root,toolroot,cohort,dep,out=map(Path,sys.argv[1:])
    sys.path.insert(0,str(dep))
    import numpy as np
    from astropy.io import fits
    from astropy.time import Time
    from astropy.wcs import WCS,FITSFixedWarning
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    proc=run_path(str(toolroot/"analizza.py"))
    pin,sha=proc["pin"],proc["sha"]
    acq=json.loads(pin(root/"acquisizione.json","acquisition").read_bytes())
    raw=pin(toolroot/"gaia.csv","gaiaCatalog").read_bytes()
    tab={r["source_id"]:r for r in csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))}
    prior=json.loads((toolroot/"riscontro.json").read_bytes())
    if prior["protocolSha256"]!=sha(toolroot/"protocollo.json"):
        raise ValueError("Eligibility report differs from its protocol")
    settings=json.loads(pin(cohort/"protocollo.json","cohortProtocol").read_bytes())
    helper=run_path(str(pin(cohort/"misura.py","cohortCode")))
    pam_path=cohort/"UVIS2wfc3_map.fits"
    if sha(pam_path)!=settings["pam"]["2"]:
        raise ValueError("PAM fingerprint differs")
    pam=fits.getdata(pam_path)
    by_source=defaultdict(Counter)
    per_band=defaultdict(Counter)
    masks=Counter()
    for row in acq["records"]:
        name=row["file"]
        start,(data,err,dq,wcs,pam_view)=proc["load"](root/"source"/name,row,pam,fits,WCS)
        epoch=Time(start,format="mjd",scale="utc").jyear
        for r in prior["eligibilityRows"]:
            entry=tab[r["source"]]
            ra,dec,ref,pmra,pmdec=(float(entry[k]) for k in ("ra","dec","ref_epoch","pmra","pmdec"))
            dt=(epoch-ref)/3600000
            xy=np.array(wcs.world_to_pixel_values(ra+dt*pmra/np.cos(np.deg2rad(dec)),dec+dt*pmdec))
            _,status=helper["measure"](np,data,err,dq,pam_view,xy,settings)
            if status!=r["byExposure"][name]:
                raise ValueError(f"Frozen first veto did not replay: {name} {r['source']}")
            if status!="CORE_DQ":
                continue
            ix,iy=np.rint(xy).astype(int)
            dy,dx=np.unravel_index(np.argmax(data[iy-4:iy+5,ix-4:ix+5]),(9,9))
            x,y=ix+dx-4,iy+dy-4
            flags=dq[y-3:y+4,x-3:x+4]
            mask=int(np.bitwise_or.reduce(flags.ravel()))
            peak=int(dq[y,x])
            masks[str(mask)]+=1
            counters=(by_source[r["source"]],per_band[row["band"]])
            for c in counters:
                c["coreVeto"]+=1
                c["core4096"]+=int(bool(mask&4096))
                c["peak4096"]+=int(bool(peak&4096))
                c["peakNonzero"]+=int(bool(peak))
                c["only4096"]+=int(mask==4096)
    summary=Counter()
    for row in by_source.values():
        summary.update(row)
    result=dict(reportSha256=sha(toolroot/"riscontro.json"),counts=summary,byBand=per_band,
                bySource=by_source,coreMasks=masks,sourcesWithCoreVeto=len(by_source),
                sourcesWithCore4096=sum(x["core4096"]>0 for x in by_source.values()),
                scientistScope="Diagnostic attribution of archived flags. The original veto is preserved.",
                scientificClosures=0)
    proc["freeze"](out,result)
    print(json.dumps(dict(counts=summary,byBand=per_band,sources=len(by_source)),sort_keys=True),flush=True)
if __name__=="__main__":
    main()
