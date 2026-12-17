"""Select a holdout-checked focus PSF in each exposure before fitting the close pair."""
from contextlib import ExitStack
from hashlib import file_digest, sha256
import json
from pathlib import Path
import runpy
import sys

base=Path(__file__).resolve().parent
baseline=runpy.run_path(str(base/"verifica-fit-due-stelle.py"))
parent=baseline["parent"]
phot=baseline["phot"]
functions=baseline["functions"]
np,fits=baseline["np"],baseline["fits"]


def need(ok,detail):
    if not ok:
        raise ValueError(detail)


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def build_stamp(image,point,areas):
    ext,det=point["extver"],point["chip"]
    sci,err,dq=(image[k,ext] for k in ("SCI","ERR","DQ"))
    seed=np.asarray(point["xy"])
    x,y=np.rint(seed).astype(int)
    if not (7<=x<sci.shape[1]-7 and 7<=y<sci.shape[0]-7):
        return None
    cut=np.s_[y-7:y+8,x-7:x+8]
    z,e,q=(np.asarray(k.section[cut]) for k in (sci,err,dq))
    yy,xx=np.mgrid[y-7:y+8,x-7:x+8]
    distance=np.hypot(xx-seed[0],yy-seed[1])
    aperture=areas[det][cut]
    good=np.isin(q,[0,64])&np.isfinite(z)&np.isfinite(e)&(e>0)&np.isfinite(aperture)&(aperture>0)
    train=good&(distance<=3)
    test=good&(distance>3)&(distance<=5)
    if train.sum()<24 or test.sum()<30:
        return None
    take=train|test
    return dict(x=xx[take],y=yy[take],data=(z*aperture)[take],err=(e*aperture)[take],
                seed=seed,chip=det,training=train[take])


def score(stamp,cube):
    x,y,z,e,seed,det,train=(stamp[k] for k in ("x","y","data","err","seed","chip","training"))
    chosen=functions["psf_at"](np,cube,seed,det)
    center=functions["solve"](np,chosen,x[train],y[train],z[train],seed)
    if center is None:
        return None
    p=functions["sample"](np,chosen,x-center[0],y-center[1])
    design=np.column_stack((p,np.ones(len(p))))
    coef,_,rank,_=np.linalg.lstsq(design[train]/e[train,None],z[train]/e[train],rcond=None)
    if rank!=2 or coef[0]<=0:
        return None
    residual=(z-design@coef)/e
    return float(np.mean(residual[train]**2)),float(np.mean(residual[~train]**2))


def select_focus(image,points,ids,training,areas,standard,focus):
    stamps={sid:build_stamp(image,points[sid],areas) for sid in ids}
    scores={}
    for sid,stamp in stamps.items():
        if stamp is None:
            continue
        c=[score(stamp,cube) for cube in (standard,*focus)]
        if all(row is not None for row in c):
            scores[sid]=c
    train=[sid for sid in scores if sid in training]
    validate=[sid for sid in scores if sid not in training]
    need(len(train)>=6 and len(validate)>=6,(len(train),len(validate)))
    quality=np.median(np.array([scores[sid] for sid in train]),axis=0)
    ix=int(np.argmin(quality[1:,0]))
    untouched=np.array([scores[sid] for sid in validate])
    rms=np.sqrt(untouched[:,:,1])
    baseline_age=float(np.median(rms[:,0]))
    tested_age=float(np.median(rms[:,ix+1]))
    return dict(focusPlaneIndexOneBased=ix+1,trainingStars=train,validationStars=validate,
                trainingMedianCoreMse=[float(v) for v in quality[:,0]],
                validationMedianStandardRmsOverErr=baseline_age,
                validationMedianFocusRmsOverErr=tested_age),focus[ix]


def main():
    contrast=base/"riscontro-vicino-ngc104.json"
    near=json.loads(contrast.read_bytes())
    target=near["gaiaDR3Source"]
    lib=base/"STDPBF_ACSWFC_F606W_SM4.fits"
    std=baseline["library"]/"STDPSF_ACSWFC_F606W_SM4.fits"
    db=json.loads((base/"custodia-modelli-focus.json").read_bytes())
    need(sha(lib)==db["sha256"] and sha(std)==baseline["psf_digest"],"Library changed")
    focus=fits.getdata(lib)
    standard=fits.getdata(std)
    need(focus.shape==(20,90,101,101),"Library shape changed")
    roots,paths,points,pins=parent["load_sources"]()
    source_sets=(set(points[root]) for root in near["exposures"])
    ids=set.intersection(*source_sets)
    previous=Path(r"O:\BKL046-NGC104-controlli-positivi-v1")
    anchor=runpy.run_path(str(previous/"verifica-astrometria.py"))
    cfg=json.loads((previous/"protocollo-astrometria-ngc104.json").read_bytes())
    gids,catalogue=anchor["catalogue"](anchor["prior"]/"gaia-dr3.csv",cfg)
    indices={str(num):i for i,num in enumerate(gids)}
    sky=catalogue[:,:2]
    chosen=[]
    for sid in sorted(ids):
        if sid in (target,near["gaiaDR3CloseNeighbour"]) or sid not in indices:
            continue
        i=indices[sid]
        arcsec=3600*np.hypot((sky[:,0]-sky[i,0])*np.cos(np.deg2rad(sky[i,1])),sky[:,1]-sky[i,1])
        if np.count_nonzero(arcsec<.85)==1:
            chosen.append(sid)
    training={ident for ident in chosen if not (sha256(ident.encode()).digest()[0]&1)}
    area={}
    pam=phot["pam_base"]
    checks=json.loads((pam/"protocollo.json").read_bytes())["files"]
    for chip in (1,2):
        path=pam/f"wfc{chip}_newpam.fits"
        need(sha(path)==checks[path.name],path)
        area[chip]=fits.getdata(path)
    ref=json.loads((base/"riscontro-fit-due-stelle-ngc104.json").read_bytes())
    results={}
    with ExitStack() as stack:
        for root,row in near["exposures"].items():
            path=paths[root]
            need(sha(path)==roots[root]["sha256"],path)
            image=stack.enter_context(fits.open(path,memmap=False))
            selection,cube=select_focus(image,points[root],chosen,training,area,standard,focus)
            fitted=baseline["extract"](image,points[root][target],row["measuredOffsetPx"],cube,area)
            ref_fit=ref["fits"][root]
            need(fitted["heldOutsideFitPixels"]==ref_fit["heldOutsideFitPixels"],root)
            results[root]=dict(focus=selection,focusFit=fitted,standardFit=ref_fit)
    comparison={}
    for idx,key in enumerate(("target","neighbour")):
        first=[r["focusFit"]["amplitudesElectronsPerSecond"][idx] for n,r in results.items()
               if n.startswith("jfdp")]
        second=[r["focusFit"]["amplitudesElectronsPerSecond"][idx] for n,r in results.items()
                if n.startswith("jfln")]
        diffs=[200*(b-a)/(a+b) for a in first for b in second]
        comparison[key]=dict(maxAbsolutePct=max(map(abs,diffs)),symmetricDifferencesPct=diffs)
    document=dict(librarySha256=sha(lib),standardSha256=sha(std),caseSha256=sha(contrast),results=results,
                  interEpoch=comparison,candidateIsolatedStars=len(chosen),heldOutStarsNeverTuneFocus=True,
                  closePairUsedToTuneFocus=False,epochIndependentModelQualification=False,
                  scientificClosures=0)
    data=(json.dumps(document,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    out=base/"riscontro-focus-due-stelle-ngc104.json"
    if sys.argv[1:]==["--verify"]:
        need(out.read_bytes()==data,"Replay differs")
    else:
        need(not sys.argv[1:],"Unknown argument")
        with out.open("xb") as stream:
            stream.write(data)
    print(json.dumps(dict(stars=len(chosen),epsfBins={k:dict(
        plane=v["focus"]["focusPlaneIndexOneBased"], controlStandard=v["focus"]["validationMedianStandardRmsOverErr"],
        controlFocus=v["focus"]["validationMedianFocusRmsOverErr"], starStandard=v["standardFit"]["holdoutRmsOverERR"],
        starFocus=v["focusFit"]["holdoutRmsOverERR"]) for k,v in results.items()},epoch=comparison)))


if __name__=="__main__":
    main()
