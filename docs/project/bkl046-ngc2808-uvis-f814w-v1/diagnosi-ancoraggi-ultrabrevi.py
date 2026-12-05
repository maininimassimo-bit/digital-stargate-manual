"""Diagnose whether inherited 4096 accounts for low UVIS subsecond anchor counts."""
import json
from pathlib import Path
from runpy import run_path
from types import SimpleNamespace
import sys

base=Path(__file__).resolve().parent
test=run_path(str(base/"verifica-carica-ultrabrevi.py"))
prior=test["prior"]
np,fits,WCS,Time=(prior[k] for k in ("np","fits","WCS","Time"))


def main():
    verify=sys.argv[1:]==["--verify"]
    assert verify or not sys.argv[1:]
    prev=base/"riscontro-carica-uvis-ultrabrevi.json"
    baseline=json.loads(prev.read_bytes())
    cfg=baseline["effectiveProtocol"]
    cfg=dict(cfg,anchorGmag=baseline["brightAnchorRange"])
    _,values=prior["ast"]["catalogue"](base/"gaia-uvis.csv",cfg)
    geofile=base/"riscontro-impronte-uvis-ultrabrevi.json"
    assert test["digest"](geofile)==baseline["inputFootprintsSha256"]
    files={r["root"]:r for r in json.loads(geofile.read_bytes())["files"]}
    observations={}
    for root in test["shorts"]:
        data=files[root]
        path=test["load"](base/"flc"/data["leaf"],data["sha256"])
        with fits.open(path,memmap=False) as h:
            epoch=float(Time(h[0].header["EXPSTART"],format="mjd",scale="utc").tcb.jyear)
            ra,dec,g,ruwe=prior["ast"]["sky"](values,epoch)
            chips={}
            for ext in (1,2):
                sci,err,dq=(h[k,ext] for k in ("SCI","ERR","DQ"))
                chip=str(sci.header["CCDCHIP"])
                pos=np.array(WCS(sci.header,fobj=h).all_world2pix(ra,dec,0,quiet=True)).T
                old=baseline["astrometry"][root][chip]
                flags=np.asarray(dq.data,dtype=np.uint16)
                q=SimpleNamespace(section=flags&0xEFFF)
                _,alternative=prior["astro"]["fit_anchors"](pos,sci,err,q,g,ruwe,cfg)
                rows=dict(archived=old,remove4096Diagnostic=alternative,
                          imagePixelsFlagged4096=int(np.count_nonzero(flags&4096)))
                chips[chip]=rows
            observations[root]=dict(shutter=h[0].header["SHUTRPOS"],chips=chips)
    out=dict(priorTrialSha256=test["digest"](prev),observations=observations,
             alternativeQualifiedScience=False,scientificClosures=0)
    data=(json.dumps(out,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    p=base/"diagnosi-ancoraggi-ultrabrevi.json"
    if verify:
        assert p.read_bytes()==data
    else:
        with p.open("xb") as f:f.write(data)
    print(json.dumps({root:{n:[r["archived"]["train"],r["archived"]["holdout"],
        r["remove4096Diagnostic"]["train"],r["remove4096Diagnostic"]["holdout"],r["remove4096Diagnostic"]["status"]]
        for n,r in rows["chips"].items()} for root,rows in observations.items()}))

if __name__=="__main__":
    main()
