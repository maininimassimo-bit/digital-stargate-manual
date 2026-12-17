"""Stress the Orion dither design with measured four-visit stellar offsets."""
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import runpy
import sys


def exact(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"SOURCE_PIN: {path.name}")
    return raw


def main(wfc, ztf, phase_folder, weight_folder, center_folder, output):
    root=Path(__file__).parent
    plan=json.loads(exact(root/"protocollo.json","23220b74d0672ea924f0fd91e1591c6a475a366c96e7ba88cee6fdbbb13da6ea"))
    phase_code=phase_folder/"fasi.py"
    exact(phase_code,plan["phaseCode"])
    baseline=json.loads(exact(phase_folder/"riscontro.json",plan["phaseReport"]))
    weights=json.loads(exact(weight_folder/"riscontro.json",plan["weightReport"]))
    centers=json.loads(exact(center_folder/"riscontro.json",plan["centreReport"]))
    tag="ZTF/Orion CCD8 q1"
    group,=[entry for entry in baseline["groups"] if entry["instrumentRegion"]==tag]
    weight,=[entry for entry in weights["groups"] if entry["region"]==tag]
    refs=group["frames"]
    assert refs==[ref for pair in centers["pairs"] for ref in pair["visits"]]
    prior=sys.argv
    try:
        sys.argv=[str(phase_code),str(wfc),str(ztf)]
        sink=StringIO()
        with redirect_stdout(sink):
            ops=runpy.run_path(str(phase_code))
    finally:
        sys.argv=prior
    assert json.loads(sink.getvalue())==baseline
    np=ops["np"]
    pixels=np.array([row["pixel"] for row in group["positions"]])
    phases=np.array([row["phaseOffsets"] for row in group["positions"]])
    assert np.array_equal(pixels,np.array([row["pixel"] for row in weight["points"]]))
    sigmas=np.array([row["sigmaRelative"] for row in weight["points"]])
    assert len(pixels)==83 and np.isfinite(sigmas).all() and (sigmas>0).all()
    aliases=np.array([[0,0],[1,0],[0,1],[1,1]])

    def ratio(positions):
        matrix=np.exp(2j*np.pi*(positions @ aliases.T))/sigmas[:,None,:,None]
        sv=np.linalg.svd(matrix,compute_uv=False)
        return sv[...,-1]/sv[...,0]

    nominal=ratio(phases[:,None,:])[:,0]
    assert np.allclose(nominal,[p["weighted"] for p in weight["points"]],rtol=0,atol=2e-15)
    threshold=plan["threshold"]
    assert int(np.count_nonzero(nominal>=threshold))==21
    maps=[{row["id"]:row for row in pair["fits"]} for pair in centers["pairs"]]
    assert [len(m) for m in maps]==[80,79]
    ids=sorted(set.intersection(*(set(m) for m in maps)))
    assert len(ids)==79
    wcs=[ops["ztf_frame"](ref)[0] for ref in refs]
    world=wcs[0].pixel_to_world_values(*pixels.T)
    cases={}
    for method in ("empirical","gaussian"):
        shifts=[]
        boundary=[]
        for ident in ids:
            measurements=[maps[i][ident][side][method]
                          for i in range(len(maps)) for side in ("first","second")]
            shifts.append([m["offset"] for m in measurements])
            boundary.append(any(m["boundary"] for m in measurements))
        shifts=np.array(shifts)
        assert shifts.shape==(79,4,2) and np.isfinite(shifts).all()
        delta=[]
        for index,w in enumerate(wcs):
            base=np.column_stack(w.world_to_pixel_values(*world))
            xy=base[:,None,:]+shifts[None,:,index,:]
            sky=w.pixel_to_world_values(xy[...,0],xy[...,1])
            xx,yy=wcs[0].world_to_pixel_values(*sky)
            delta.append(np.stack([xx,yy],axis=-1)-pixels[:,None,:])
        translated=np.stack(delta,axis=2)
        assert translated.shape==(83,79,4,2) and np.isfinite(translated).all()
        relative=translated-translated[:,:,:1,:]
        stressed=ratio(phases[:,None,:,:]-relative)
        assert np.isfinite(stressed).all()
        above=stressed>=threshold
        qualified=nominal>=threshold
        inner=~np.array(boundary)
        assert inner.any()

        def describe(kept):
            accepted=above[:,kept]
            count=accepted.sum(axis=0)
            return dict(scenarios=int(kept.sum()),scenarioCountsAbove={
                "minimum":int(count.min()),"median":float(np.median(count)),"maximum":int(count.max())},
                sitesAlwaysAbove=int(np.count_nonzero(accepted.all(axis=1))),
                nominallyAboveSitesEverBelow=int(np.count_nonzero(qualified & ~accepted.all(axis=1))),
                nominallyBelowSitesEverAbove=int(np.count_nonzero(~qualified & accepted.any(axis=1))))

        cases[method]=dict(all=describe(np.full(len(ids),True)),interiorOnly=describe(inner),
                           boundaryStars=int((~inner).sum()),
                           scenarios=[dict(sourceId=ident,detectorOffsets=shift.tolist(),
                                           boundary=bool(edge),sitesAbove=int(good.sum()),
                                           aboveToBelow=int(np.count_nonzero(qualified & ~good)),
                                           belowToAbove=int(np.count_nonzero(~qualified & good)))
                                      for ident,shift,edge,good in zip(ids,shifts,boundary,above.T,strict=True)],
                           sites=[dict(pixel=xy.tolist(),nominal=float(orig),
                                       scenarioP05=float(np.quantile(results,.05)),
                                       scenarioMedian=float(np.median(results)),
                                       scenarioP95=float(np.quantile(results,.95)))
                                  for xy,orig,results in zip(pixels,nominal,stressed,strict=True)])
    result=dict(schema="BKL046_ZTF_ORION_OBSERVED_CENTRE_DITHER_V1",historicalReportExact=True,
        protocolSha256="23220b74d0672ea924f0fd91e1591c6a475a366c96e7ba88cee6fdbbb13da6ea",refs=refs,checkedSites=len(pixels),matchedFourVisitStars=len(ids),
        nominalSitesAbove=int(np.count_nonzero(nominal>=threshold)),models=cases,
        astrometricProbabilityModelQualified=False,nativeExecutions=0,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(result,writer,sort_keys=True,allow_nan=False,indent=2)
        writer.write("\n")


if __name__=="__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))