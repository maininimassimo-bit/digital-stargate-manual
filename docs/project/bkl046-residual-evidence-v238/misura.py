"""Patch only the center choice in the verified v237 replay."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys
from tempfile import TemporaryDirectory

def h(raw):
    return sha256(raw).hexdigest()

def read(path,pin):
    raw=path.read_bytes()
    if h(raw)!=pin:
        raise ValueError("baseline pin differs: "+str(path))
    return raw

def edit(value,old,new):
    assert value.count(old)==1,old
    return value.replace(old,new)

def main(deps,baseline,plan_path,out):
    plan=json.loads(plan_path.read_bytes())
    before=json.loads(read(baseline/"riscontro-dettaglio.json",plan["baselineReport"]))
    raw=read(baseline/"misura.py",plan["baselineCode"]).decode()
    protocol=read(baseline/"protocollo.json",plan["baselinePlan"])
    replacement="""
    def transferred_center(exp, target_wcs):
        pairs=[row for row in obs["rows"] if row["file"]!=exp["file"] and
               all(row[key]==exp[key] for key in ("visit","band","chip"))]
        assert len(pairs)==1 and pairs[0]["state"]=="REJECTED_CORE_DQ"
        peer=pairs[0]
        source=pin(photo/peer["file"],exposure_plan["inputs"][peer["file"]])
        sx,sy=peer["wcsSeed"]
        with fits.open(BytesIO(source),memmap=False) as match:
            from astropy.wcs import WCS
            original=match["SCI",1]
            assert original.header["CCDCHIP"]==exp["chip"]
            matrix=original.data.astype(float)
            good=(match["DQ",1].data==0)&np.isfinite(matrix)
            lo,hi=plan["skyRadii"]
            y,x=np.ogrid[:matrix.shape[0],:matrix.shape[1]]
            radius=(x-sx)**2+(y-sy)**2
            ann=(radius>=lo**2)&(radius<=hi**2)
            sky=ann&good
            core=(radius<=plan["fitRadius"]**2)&good
            threshold=plan["thresholds"]
            if sky.sum()<threshold["minSkyValidFraction"]*ann.sum() or core.sum()<threshold["minCoreValid"]:
                return peer["file"],None
            wy,wx=np.nonzero(core)
            signal=np.maximum(0,matrix[wy,wx]-np.median(matrix[sky]))
            if signal.sum()<=0:
                return peer["file"],None
            center=(float(signal@wx/signal.sum()),float(signal@wy/signal.sum()))
            projected=target_wcs.world_to_pixel(WCS(original.header,match).pixel_to_world(*center))
            if not np.isfinite(projected).all():
                return peer["file"],None
            return peer["file"],np.asarray(projected,dtype=float)

"""
    raw=edit(raw,'    records=[]\n',replacement+'    records=[]\n')
    raw=edit(raw,'            hdr=sci.header\n','            hdr=sci.header\n            from astropy.wcs import WCS\n            target_wcs=WCS(hdr,f)\n')
    a=raw.index('        cube,grid=focus[exp["band"]]')
    b=raw.index('        metrics={}',a)
    raw=raw[:a]+"""
        peer_file,projected=transferred_center(exp,target_wcs)
        if projected is None:
            records.append(dict(target,**masks,peer=peer_file,status="PEER_POSITION_INSUFFICIENT")); continue
        delta=projected-centre
        peer_data=dict(peer=peer_file,peerPosition=projected.tolist(),peerOffsetFromWcsSeed=delta.tolist())
        if np.linalg.norm(delta)>max_transfer:
            records.append(dict(target,**masks,**peer_data,status="PEER_POSITION_OUTSIDE_SCOPE")); continue
        ox,oy=projected-[cx,cy]
        cube,grid=focus[exp["band"]]
        node=nearest(grid,projected+[dx,dy],chip)
        focus_grid=[(plane,ox,oy) for plane in range(0,len(cube),2)]
        circular_fixed=[(family,width,1.,0.,ox,oy)
                        for family,width in product(template["modelFamilies"],template["widths"])]
        # Empirical pixels outside the aperture are never fitted or scored.
        support=core|wing
        def wing_bank(plane):
            result=np.zeros(xx.size)
            result[support]=sample(cube[plane,node],xx.ravel()[support]-ox,yy.ravel()[support]-oy)
            return result
        banks={"circular":(circular_fixed,np.array([fraction(*params,quad).ravel() for params in circular_fixed])),
               "focus":(focus_grid,np.array([wing_bank(plane) for plane,_,_ in focus_grid]))}
"""+raw[b:]
    raw=edit(raw,'centerGridBoundary=any(abs(p)==max(map(abs,offsets)) for p in parameters[-2:]),',
             'centerFixedByPeer=True,')
    raw=edit(raw,'        records.append(dict(target,**masks,sky=sky,node=node,status="SCORED",metrics=metrics,',
             '        records.append(dict(target,**masks,**peer_data,sky=sky,node=node,status="SCORED",metrics=metrics,')
    scope={"__name__":"baseline_with_peer_centers","max_transfer":plan["maximumTransferDisplacementPx"]}
    exec(compile(raw,"pinned_v237_peer_center_sensitivity.py","exec"),scope)
    with TemporaryDirectory() as tmp:
        local=Path(tmp)
        (local/"protocollo.json").write_bytes(protocol)
        result=local/"riscontro.json"
        scope["run"](deps,local/"protocollo.json",result)
        observed=json.loads(result.read_bytes())
    lookup={row["file"]:row for row in before["exposures"] if row["status"]=="SCORED"}
    for row in observed["exposures"]:
        if row["status"]=="SCORED":
            previous=lookup[row["file"]]
            assert previous["corePixels"]==row["corePixels"] and previous["wingPixelsObserved"]==row["wingPixelsObserved"]
            row["priorMetrics"]={role:{k:v for k,v in metrics.items() if k!="wingPrediction"}
                                 for role,metrics in previous["metrics"].items()}
    baseline_visit={(band["band"],visit["visit"]):visit for band in before["results"] for visit in band["visits"]}
    for band in observed["results"]:
        for visit in band["visits"]:
            old=baseline_visit[band["band"],visit["visit"]]
            visit["priorRatios"]={key:old[key] for key in ("pixelL2","absIntegrated")}
    observed.update(schema=plan["schema"],transferProtocolSha256=h(plan_path.read_bytes()),
                    priorReportSha256=plan["baselineReport"],absoluteAstrometricTruth=False)
    with out.open("x",encoding="utf-8",newline="\n") as f:
        f.write(json.dumps(observed,sort_keys=True,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
