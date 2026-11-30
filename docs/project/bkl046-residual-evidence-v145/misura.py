"""Measure centroid transfer across separate observing epochs of the LMC calibration field."""
from collections import Counter
import csv
from hashlib import file_digest, sha256
from io import StringIO
import json
from pathlib import Path
import sys
import warnings

METHODS = ("direct", "symmetric")
ORIGINAL_METHODS = ("peak3", "fixed5", "fixed7")


def read(path, digest):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==digest,path
    return raw


def helper(path, digest, name):
    scope={"__name__":"verified_helper"}
    exec(compile(read(path,digest),str(path),"exec"),scope)
    return scope[name]


def masked_measurement(np, image, err, dq, xy, plan):
    """Re-use the exact window geometry and support checked in v141."""
    x,y=np.rint(xy).astype(int)
    height,width=image.shape
    if not (6<=x<width-6 and 6<=y<height-6):
        return {},{m:"EDGE" for m in METHODS},0
    patch=np.s_[y-6:y+7,x-6:x+7]
    values=image[patch].astype(float)
    errors=err[patch].astype(float)
    flags=dq[patch]
    core_flags=flags[3:10,3:10]
    hot=(core_flags&plan["hotBit"])!=0
    number=int(hot.sum())
    if not 1<=number<=plan["maxHotPixels"] or (core_flags&~plan["hotBit"]).any():
        return {},{m:"MASK_OUT_OF_SCOPE" for m in METHODS},number
    clean=np.isfinite(values)&np.isfinite(errors)&(errors>0)
    uv=np.arange(-6,7)
    radial=np.maximum(abs(uv[:,None]),abs(uv[None,:]))
    sky=(flags==0)&clean&(radial>=5)
    if sky.sum()<45 or not clean[3:10,3:10].all():
        return {},{m:"SKY_OR_ERR_SUPPORT" for m in METHODS},number
    iy,ix=np.mgrid[-3:4,-3:4]
    inner=np.maximum(abs(ix),abs(iy))<=1
    signal=values[3:10,3:10]-np.median(values[sky])
    core_err=errors[3:10,3:10]
    status,points={},{}
    for method,masked in (("direct",hot),("symmetric",hot|hot[::-1,::-1])):
        keep=~masked
        status[method]="INSUFFICIENT_CLEAN_GEOMETRY"
        if keep.sum()<plan["minPixels"] or not keep[inner].all():
            continue
        if values[3:10,3:10][keep].max()>=45000:
            status[method]="HIGH_PEAK"
            continue
        net=signal[keep]
        if net.sum()/np.linalg.norm(core_err[keep])<plan["minSNR"]:
            status[method]="LOW_SNR"
            continue
        weights=np.maximum(net,0)
        delta=[float(np.dot(grid[keep],weights)/weights.sum()) for grid in (ix,iy)]
        points[method]=[float(x+delta[0]),float(y+delta[1])]
        status[method]="MEASURED"
    return points,status,number


def main(out, root, volume, deps, expected):
    sys.path.insert(0,str(deps))
    import astropy
    from astropy import units as u
    from astropy.coordinates import SkyCoord,get_body_barycentric
    from astropy.io import fits
    from astropy.time import Time
    from astropy.wcs import WCS,FITSFixedWarning
    import numpy as np
    assert (np.__version__,astropy.__version__)==("2.3.5","7.2.0")
    warnings.filterwarnings("ignore",category=FITSFixedWarning)

    p=json.loads(read(out/"protocollo.json",expected))
    anchor_root=volume/p["anchorFolder"]
    original=json.loads(read(anchor_root/"acquisition.json",p["anchorManifest"]))
    ref,=[entry for entry in original["entries"] if entry["file"]==p["anchor"]+"_flc.fits"]
    assert ref["seconds"]==349
    manifest=json.loads(read(root/"acquisition.json",p["acquisition"]))
    frozen=json.loads(read(root/"acquisition-plan.json",manifest["planSha256"]))
    read(root/"catalogo.csv",frozen["catalogSha256"])
    captures=[(anchor_root/"source"/ref["file"],ref)]
    captures.extend((root/"source"/entry["file"],entry) for entry in manifest["entries"])
    assert len(captures)==6
    read(out/"query.adql",p["querySha256"])
    gaia_root=volume/"BKL046-WFC3-47Tuc-Gaia-centri-v1"
    peak=helper(gaia_root/"misura.py",p["peakCode"],"measurement")
    fixed=helper(volume/"BKL046-WFC3-47Tuc-finestre-fisse-v1"/"misura.py",p["fixedCode"],"center")
    table=list(csv.DictReader(StringIO(read(out/"gaia-covarianza.csv",p["catalog"]).decode("utf-8-sig"))))
    ids=[r["source_id"] for r in table]
    assert len(set(ids))==len(ids)==p["catalogRows"]

    def values(key, missing=0.):
        return np.array([float(r[key]) if r[key] else missing for r in table])

    roles=["holdout" if sha256(s.encode()).digest()[0]%2 else "training" for s in ids]
    clean=np.isfinite(values("ruwe",np.nan)) & (values("ruwe",np.nan)<=1.4)
    for key in ("pmra","pmdec","ra_error","dec_error"):
        clean &= np.isfinite(values(key,np.nan))
    peak_plan=dict(peakSearchPx=4,maximumSaturationElectrons=45000,minimumPatchSNR=20)
    fixed_plan=dict(minSkyPixels=45,minSNR=20,maxPeak=45000)
    cone=SkyCoord(*p["referenceCone"][:2],unit="deg")
    fields={}
    exposures=[]
    for path,receipt in captures:
        with path.open("rb") as stream:
            assert file_digest(stream,"sha256").hexdigest()==receipt["sha256"]
        assert path.stat().st_size==receipt["bytes"]
        with fits.open(path,memmap=False) as file:
            header=file[0].header
            name=header["ROOTNAME"].lower()
            assert receipt["file"]==name+"_flc.fits"
            assert [header["TARGNAME"],header["PROPOSID"],header["EXPTIME"]]==p["observations"][name]
            assert header["FILTER"]=="F606W" and header["EXPFLAG"]=="NORMAL" and header["SCAN_TYP"]=="N"
            exposures.append(dict(observation=name,mjd=header["EXPSTART"],roll=header["PA_V3"]))
            epoch=Time((header["EXPSTART"]+header["EXPEND"])/2,format="mjd",scale="utc")
            dt=epoch.tcb.jyear-values("ref_epoch")
            lon=np.deg2rad(values("ra")+dt*values("pmra")/3.6e6/np.cos(np.deg2rad(values("dec"))))
            lat=np.deg2rad(values("dec")+dt*values("pmdec")/3.6e6)
            vect=np.array([np.cos(lat)*np.cos(lon),np.cos(lat)*np.sin(lon),np.sin(lat)])
            earth=get_body_barycentric("earth",epoch).xyz.to_value("au")
            vect-=earth[:,None]*np.deg2rad(np.maximum(0.,values("parallax"))/3.6e6)
            position=SkyCoord(x=vect[0]*u.one,y=vect[1]*u.one,z=vect[2]*u.one,
                              representation_type="cartesian",frame="icrs").spherical
            distance=vect/np.linalg.norm(vect,axis=0)
            dec=position.lat.deg
            order=np.argsort(dec,kind="stable")
            sorted_dec=dec[order]
            half=1.2/3600
            isolated=np.ones(len(ids),dtype=bool)
            for idx, dec0 in enumerate(dec):
                first,last=np.searchsorted(sorted_dec,[dec0-half,dec0+half])
                nears=order[first:last]
                nears=nears[nears!=idx]
                if len(nears):
                    chord=np.linalg.norm(distance[:,nears]-distance[:,idx,None],axis=0)
                    isolated[idx]=not (chord<2*np.sin(np.deg2rad(half)/2)).any()
            for sci in (h for h in file if h.name=="SCI"):
                chip=int(sci.header["CCDCHIP"])
                assert sci.header["BUNIT"]=="ELECTRONS" and (name,chip) not in fields
                wcs=WCS(sci.header,file).celestial
                height,width=sci.shape
                edge=np.linspace(0,1,50)
                xs=np.concatenate([edge,edge,edge*0,edge*0+1])*(width-1)
                ys=np.concatenate([edge*0,edge*0+1,edge,edge])*(height-1)
                footprint=float(cone.separation(wcs.pixel_to_world(xs,ys)).deg.max())
                assert footprint+.001 < p["referenceCone"][2],(name,chip,footprint)
                candidates=np.array(wcs.world_to_pixel_values(position.lon.deg,position.lat.deg)).T
                inside=(candidates[:,0]>=0)&(candidates[:,0]<width)&(candidates[:,1]>=0)&(candidates[:,1]<height)
                rows={}
                diagnostic={method:Counter() for method in ("fixed5","fixed7","gaiaSolution")}
                sci_data,err,dq=sci.data,file["ERR",sci.ver].data,file["DQ",sci.ver].data
                for idx in np.where(inside)[0]:
                    xy=candidates[idx]
                    row=dict(role=roles[idx],projection=xy.tolist(),verdicts={},center={})
                    rows[ids[idx]]=row
                    if not clean[idx] or not isolated[idx]:
                        flag="GAIA_QUALITY" if not clean[idx] else "CATALOG_NEIGHBOR"
                        row["verdicts"]={method:flag for method in ORIGINAL_METHODS}
                        if flag=="GAIA_QUALITY":
                            diagnostic["gaiaSolution"][table[idx]["astrometric_params_solved"]]+=1
                        continue
                    flag, found=peak(np,sci_data,err,dq,*xy,peak_plan)
                    row["verdicts"]["peak3"]=flag
                    if found:
                        row["center"]["peak3"]=found["center"]
                        row["peak"]=found["peak"]
                    for method,radius in (("fixed5",2),("fixed7",3)):
                        flag, point=fixed(np,sci_data,err,dq,xy,radius,fixed_plan)
                        row["verdicts"][method]=flag
                        if flag=="CORE_DQ_OR_ERR":
                            x,y=np.rint(xy).astype(int)
                            patch=np.s_[y-radius:y+radius+1,x-radius:x+radius+1]
                            flags=dq[patch]
                            bad=np.asarray(err[patch],dtype=float)
                            signature=int(np.bitwise_or.reduce(flags.ravel()))
                            reason="NONE" if not signature else str(signature)
                            diagnostic[method][reason]+=1
                            if not np.isfinite(bad).all() or (bad<=0).any():
                                diagnostic[method]["INVALID_ERR"]+=1
                        if point:
                            row["center"][method]=point
                peaks=Counter(tuple(r["peak"]) for r in rows.values() if "peak" in r)
                for row in rows.values():
                    if "peak" in row and peaks[tuple(row["peak"])]>1:
                        del row["center"]["peak3"]
                        row["verdicts"]["peak3"]="DUPLICATE_PEAK"
                for row in rows.values():
                    old=row["center"]
                    row["baseline"]=len(old)==3
                    if row["baseline"]:
                        row["center"]={mode:old["fixed7"] for mode in METHODS}
                        row["verdicts"]={mode:"MEASURED" for mode in METHODS}
                        row["origin"]="CLEAN"
                    elif name!=p["anchor"] and row["verdicts"]["fixed7"]=="CORE_DQ_OR_ERR":
                        center,state,npix=masked_measurement(np,sci_data,err,dq,row["projection"],p)
                        row.update(center=center,verdicts=state,origin="HOT_MASK",hotPixels=npix)
                    else:
                        reason=row["verdicts"]["fixed7"]
                        row["center"]={}
                        row["verdicts"]={mode:"OTHER_BASELINE_REQUIREMENT" if reason=="MEASURED" else reason for mode in METHODS}
                        row["origin"]="NO_RECOVERY"
                training=[r for r in rows.values() if r["role"]=="training" and len(r["center"])==2]
                if len(training)<8:
                    offsets={}
                else:
                    offsets={method:np.median([np.array(r["center"][method])-r["projection"] for r in training],axis=0)
                         for method in METHODS}
                fields[name,chip]=dict(wcs=wcs,rows=rows,training=len(training),offsets=offsets,footprint=footprint,wcsName=sci.header["WCSNAME"],pipelineMatches=sci.header.get("NMATCHES"),diagnostic=diagnostic)

    assert len(fields)==12 and len(exposures)==6
    def stats(d):
        d=np.asarray(d)
        return dict(median=float(np.median(d)),p90=float(np.quantile(d,.9)),aboveQuarter=int((d>.25).sum()))

    def training_check(anchor,current,minimum):
        a,b=(f["rows"] for f in (anchor,current))
        train_a={sid:r for sid,r in a.items() if r["role"]=="training" and len(r["center"])==2}
        train_b={sid:r for sid,r in b.items() if r["role"]=="training" and len(r["center"])==2}
        common=sorted(set(train_a)&set(train_b))
        summary=dict(commonTraining=len(common),folds=[])
        if len(common)<minimum:
            return dict(summary,outcome="ABSTAIN_INSUFFICIENT_TRAINING_PAIRS")
        aw,bw=anchor["wcs"],current["wcs"]
        def transport(xy):
            return np.array(aw.world_to_pixel_values(*bw.pixel_to_world_values(*xy.T))).T

        def fold(sid):
            return sha256(sid.encode()).digest()[1]%p["trainingFolds"]

        def offset(rows, omitted):
            data=[np.asarray(row["center"]["symmetric"])-row["projection"] for sid,row in rows.items() if fold(sid)!=omitted]
            return (len(data),np.median(data,axis=0)) if len(data)>=p["minimumTrainingPerFit"] else (len(data),None)

        rows=[]
        for k in range(p["trainingFolds"]):
            chosen=[sid for sid in common if fold(sid)==k]
            aset,aoff=offset(train_a,k)
            bset,boff=offset(train_b,k)
            result=dict(fold=k,fitA=aset,fitB=bset,validation=len(chosen),valid=aoff is not None and boff is not None)
            summary["folds"].append(result)
            if not result["valid"]:
                return dict(summary,outcome="ABSTAIN_INSUFFICIENT_FIT_SUPPORT")
            if not chosen:
                continue
            ref_a=np.asarray([train_a[sid]["projection"] for sid in chosen])
            ref_b=np.asarray([train_b[sid]["projection"] for sid in chosen])
            center_a=np.asarray([train_a[sid]["center"]["symmetric"] for sid in chosen])
            center_b=np.asarray([train_b[sid]["center"]["symmetric"] for sid in chosen])
            vectors=(transport(center_b-boff)-(center_a-aoff))-(transport(ref_b)-ref_a)
            scores=np.linalg.norm(vectors,axis=1)
            assert np.isfinite(scores).all()
            rows.extend(dict(sourceId=sid,fold=k,residual=float(value)) for sid,value in zip(chosen,scores,strict=True))
        assert len(rows)==len(common) and len({x["sourceId"] for x in rows})==len(common)
        metric=stats([x["residual"] for x in rows])
        verdict="PASS" if metric["p90"]<=p["maxTrainingP90Pixels"] else "ABSTAIN_TRAINING_P90"
        return dict(summary,outcome=verdict,metrics=metric,rows=rows)

    def relative_fit(a,b,selected,to_anchor):
        train=sorted(s for s in set(a)&set(b) if a[s]["role"]==b[s]["role"]=="training"
                     and len(a[s]["center"])==len(b[s]["center"])==2)
        out=dict(training=len(train))
        if len(train)<p["minimumCommonTrainingPairs"]:
            return dict(out,state="INSUFFICIENT_TRAINING")

        def data(ids):
            x=np.array([a[s]["projection"] for s in ids])
            y=np.array([b[s]["projection"] for s in ids])
            xa=np.array([a[s]["center"]["symmetric"] for s in ids])
            xb=np.array([b[s]["center"]["symmetric"] for s in ids])
            return x,to_anchor(xb)-xa,to_anchor(y)-x

        tr,dr,pr=data(train)
        te,de,pe=data(selected)
        mean=tr.mean(axis=0)
        matrix=np.column_stack((np.ones(len(train)),(tr-mean)/1000))
        evaluate=np.column_stack((np.ones(len(selected)),(te-mean)/1000))
        cond=float(np.linalg.cond(matrix))
        span=float(np.ptp(tr,axis=0).min())
        out.update(condition=cond,minSpan=span)
        if cond>p["maxFitCondition"] or span<p["minFitSpan"]:
            return dict(out,state="INSUFFICIENT_GEOMETRY")
        modes={}
        details=[dict(sourceId=sid,transportPx=float(np.linalg.norm(value)),scores={})
                 for sid,value in zip(selected,pe,strict=True)]
        for role,y,ys in (("epoch",dr-pr,de-pe),("static",dr,de)):
            for geometry,g,ge in (("translation",matrix[:,:1],evaluate[:,:1]),("affine",matrix,evaluate)):
                w=np.ones(len(train))
                ncols=g.shape[1]
                for _ in range(p["reweights"]+1):
                    weights=np.sqrt(w)[:,None]
                    coefficients,_,rank,_=np.linalg.lstsq(g*weights,y*weights,rcond=None)
                    assert rank==ncols
                    radii=np.linalg.norm(y-g@coefficients,axis=1)
                    w=p["huberPixels"]/np.maximum(radii,p["huberPixels"])
                distance=np.linalg.norm(ys-ge@coefficients,axis=1)
                tag=role+"_"+geometry
                modes[tag]=dict(test=stats(distance),training=stats(radii))
                for row,value in zip(details,distance,strict=True):
                    row["scores"][tag]=float(value)
        probe=np.zeros((len(train),2,7))
        probe[:,0,:3]=matrix
        probe[:,1,3:6]=matrix
        probe[:,:,6]=pr
        transformed=np.zeros((len(selected),2,7))
        transformed[:,0,:3]=evaluate
        transformed[:,1,3:6]=evaluate
        transformed[:,:,6]=pe
        w=np.ones(len(train))
        for _ in range(p["reweights"]+1):
            scaled=probe*np.sqrt(w)[:,None,None]
            params,_,rank,singular=np.linalg.lstsq(scaled.reshape(-1,7),
                (dr*np.sqrt(w)[:,None]).ravel(),rcond=None)
            assert rank==7
            resid=dr-probe@params
            radius=np.linalg.norm(resid,axis=1)
            w=p["huberPixels"]/np.maximum(radius,p["huberPixels"])
        distance=np.linalg.norm(de-transformed@params,axis=1)
        free=dict(beta=float(params[-1]),condition=float(singular[0]/singular[-1]),
                  test=stats(distance),training=stats(radius),rows=[])
        for sid,value in zip(selected,distance,strict=True):
            free["rows"].append(dict(sourceId=sid,errorPx=float(value)))
        return dict(out,state="EVALUATED",scores=modes,rows=details,freeTransport=free)

    comparisons=[]
    for exposure in p["targets"]:
        for source_chip in (1,2):
          for chip in (1,2):
            current=fields[exposure,chip]
            anchor=fields[p["anchor"],source_chip]
            guard=training_check(anchor,current,p["minimumCommonTrainingPairs"])
            sensitivity=training_check(anchor,current,p["sensitivityMinimumCommonTrainingPairs"])
            a,b=anchor["rows"],current["rows"]
            intersection=sorted(s for s in set(a)&set(b) if a[s]["role"]==b[s]["role"]=="holdout")
            selected=[s for s in intersection if len(a[s]["center"])==len(b[s]["center"])==2]
            a_wcs,b_wcs=anchor["wcs"],current["wcs"]

            def to_anchor(xy):
                return np.array(a_wcs.world_to_pixel_values(*b_wcs.pixel_to_world_values(*xy.T))).T

            result=dict(exposure=exposure,anchorChip=source_chip,chip=chip,holdoutOverlap=len(intersection),paired=len(selected),cleanPairs=sum(a[s]["baseline"] and b[s]["baseline"] for s in intersection), recoveredPairs=sum(b[s]["origin"]=="HOT_MASK" for s in selected),
                        training=[anchor["training"],current["training"]],trainingCheck=guard,sensitivity=sensitivity,measures={},rows=[])
            for s in intersection:
                result["rows"].append(dict(sourceId=s,anchorState=a[s]["verdicts"],targetState=b[s]["verdicts"],anchorOrigin=a[s]["origin"],targetOrigin=b[s]["origin"],strictPair=a[s]["baseline"] and b[s]["baseline"]))
            if len(selected)<p["minimumCommonPairs"]:
                result["state"]="INSUFFICIENT_COMMON_PAIRS"
                comparisons.append(result)
                continue
            if not anchor["offsets"] or not current["offsets"]:
                result["state"]="INSUFFICIENT_TRAINING"
                comparisons.append(result)
                continue
            result["state"]="EVALUATED"
            result["relativeDiagnostic"]=relative_fit(a,b,selected,to_anchor)
            admitted=set(selected)
            retained={r["sourceId"]:r for r in result["rows"] if r["sourceId"] in admitted}
            native_a=np.array([a[s]["projection"] for s in selected])
            native_b=np.array([b[s]["projection"] for s in selected])
            proper_motion=to_anchor(native_b)-native_a
            result["epochTransport"]=stats(np.linalg.norm(proper_motion,axis=1))
            for method in METHODS:
                ax=np.array([a[s]["center"][method] for s in selected])
                bx=np.array([b[s]["center"][method] for s in selected])
                raw=np.linalg.norm(to_anchor(bx)-ax-proper_motion,axis=1)
                corrected=np.linalg.norm(to_anchor(bx-current["offsets"][method])-(ax-anchor["offsets"][method])-proper_motion,axis=1)
                result["measures"][method]=dict(raw=stats(raw),translation=stats(corrected))
                for sid,v,w in zip(selected,raw,corrected,strict=True):
                    retained[sid].setdefault("distances",{})[method]=[float(v),float(w)]
            comparisons.append(result)
    assert len(comparisons)==20
    projected=[dict(exposure=name,chip=chip,training=cell["training"],coneFootprintDegrees=cell["footprint"],wcsName=cell["wcsName"],pipelineMatches=cell["pipelineMatches"],diagnostic=cell["diagnostic"],
                   recoveryByRole={role:sum(r["role"]==role and r["origin"]=="HOT_MASK" and len(r["center"])==2 for r in cell["rows"].values()) for role in ("training","holdout")},
                   counts={k:dict(Counter(r["verdicts"][k] for r in cell["rows"].values())) for k in METHODS})
               for (name,chip),cell in sorted(fields.items())]
    report=dict(schema=p["schema"],protocolSha256=expected,projected=projected,comparisons=comparisons,
                actualLateExposureMasks=True,independentVisit=True,independentField=False,exposures=exposures,absoluteTruth=False,nativeExecutions=0,scientificClosures=0)
    raw=(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    with (out/"riepilogo.json").open("xb") as file:
        file.write(raw)
    print(sha256(raw).hexdigest())


if __name__=="__main__":
    main(*map(Path,sys.argv[1:5]),sys.argv[5])
