"""Quantify the relative WCS offset for the two Omega Centauri long frames."""
from contextlib import ExitStack
from hashlib import file_digest
import json
from pathlib import Path
from runpy import run_path
import sys

base=Path(__file__).resolve().parent
fpr=Path(r"O:\BKL046-UVIS-F814W-omega-FPR-v1")
source=Path(r"O:\BKL046-UVIS-F814W-replica-archivio-v1")
loader=run_path(str(source/"verifica-carica-omega-uvis.py"))
previous=loader["prior"]
astro=previous["astro"]
np,fits,WCS=(previous[k] for k in ("np","fits","WCS"))

def digest(path):
    with path.open("rb") as f:return file_digest(f,"sha256").hexdigest()

def main():
    assert sys.argv[1:] in ([],["--verify"])
    verify=bool(sys.argv[1:])
    selected_path=base/"inputs.json"
    selected=json.loads(selected_path.read_bytes())["frames"]
    fit_path=fpr/"riscontro-astrometria-fpr-v2.json"
    fit=json.loads(fit_path.read_bytes())
    assert fit["chipExposurePasses"]==8
    with ExitStack() as stack:
        frames={}
        for root,row in selected.items():
            world={}
            path=loader["load"](source/"flc"/row["file"],row["sha256"])
            h=stack.enter_context(fits.open(path,memmap=False))
            for ext in (1,2):
                science=h["SCI",ext]
                chip=str(science.header["CCDCHIP"])
                quality=fit["frames"][root]["chips"][chip]
                assert quality["status"]=="PASS"
                world[chip]=(WCS(science.header,fobj=h),science.shape,np.array(quality["coef"]))
            frames[root]=world
        pairs={}
        for source_root,world in frames.items():
            peer_root,=(r for r in frames if r!=source_root)
            for chip,(src,(ny,nx),first) in world.items():
                peer,(hy,hx),second=frames[peer_root][chip]
                yy,xx=np.mgrid[32:ny-32:40,32:nx-32:40]
                p=np.column_stack((xx.ravel(),yy.ravel()))
                q=peer.all_world2pix(src.all_pix2world(p,0),0,quiet=True)
                ok=np.isfinite(q).all(axis=1)&(q[:,0]>=32)&(q[:,0]<hx-32)&(q[:,1]>=32)&(q[:,1]<hy-32)
                p,q=p[ok],q[ok]
                corrected_p=p+astro["design"](p)@first
                corrected_q=q+astro["design"](q)@second
                morphed=peer.all_world2pix(src.all_pix2world(corrected_p,0),0,quiet=True)
                delta=np.linalg.norm(morphed-corrected_q,axis=1)
                assert np.isfinite(delta).all() and len(delta)>0
                pairs[f"{source_root}/{chip}"]=dict(peer=peer_root,count=len(delta),
                    p50=float(np.quantile(delta,.50)),p90=float(np.quantile(delta,.90)),
                    maximum=float(delta.max()),fractionWithinPoint75=float((delta<=.75).mean()))
    data=dict(qualifiedAstrometrySha256=digest(fit_path),inputsSha256=digest(selected_path),
        diagnostic="Relative change in same-chip correspondences inferred from held-out-qualified affine models.",
        usesMasks=False,units="native pixels",pairs=pairs,scientificClosures=0)
    raw=(json.dumps(data,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    path=base/"riscontro-wcs-relativa-omega.json"
    if verify:
        assert path.read_bytes()==raw
    else:
        with path.open("xb") as f:f.write(raw)
    print(json.dumps(pairs))

if __name__=="__main__":
    main()

