"""Compare spatial ranks in PS1 r and ZTF r on jointly clean sky samples."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


SOURCE="BKL046-ZTF-M20-Riferimenti-r-Inventario-20261207"
PINS={
    "coverageProgram":"4a7f164a0f614ac9ff94d1f59df9f7e9df3d9b2bd3f764975b86ff1ebe1ae8cd",
    "coverageReport":"4005c2fbcef80362a07be01a6cb4b275c86d4c02c9aeb7a2001887a734cfD1c6".lower(),
    "zeroPointProgram":"59fb95288386371cad68f71a4d7beca619b1e3a7ccd5f6e1db892a4d4357cc5a",
}
SITE='        old_distance={label:float(center.separation(SkyCoord(*value,unit=u.deg)).deg)'
CALL='        compare(np,tools,visits,env,paths,base,xs,ys,sky,clean,image[iy,ix],coverage)\n'


def need(value,reason):
    if not value:
        raise ValueError(reason)


def pinned(path,key):
    raw=path.read_bytes()
    need(sha256(raw).hexdigest()==PINS[key],"SOURCE_PIN:"+key)
    return raw


def ranks(np,values):
    order=np.argsort(values,kind="stable")
    sorted_array=values[order]
    edges=np.r_[0,np.flatnonzero(sorted_array[1:]!=sorted_array[:-1])+1,len(values)]
    out=np.empty(len(values),dtype=float)
    for left,right in zip(edges[:-1],edges[1:],strict=True):
        out[order[left:right]]=(left+right-1)/2
    return out


def correlation(np,left,right):
    if len(left)<12 or np.ptp(left)==0 or np.ptp(right)==0:
        return None
    return float(np.corrcoef(ranks(np,left),ranks(np,right))[0,1])


def main(root,work):
    module=root/SOURCE/"copertura.py"
    source=pinned(module,"coverageProgram").decode("utf-8-sig")
    previous=json.loads(pinned(root/SOURCE/"riscontro.json","coverageReport"))
    scale=root/"BKL046-ZTF-Fondo-Contrasti-Osservati-20261207"/"contrasti.py"
    pinned(scale,"zeroPointProgram")
    scale_fn=runpy.run_path(str(scale))["scales"]
    need(source.count(SITE)==1,"COVERAGE_HOOK")
    report={}

    def compare(np,tools,visits,env,paths,base,xs,ys,sky,clean,ps1_values,coverage):
        need(coverage==previous["coverage"],"COVERAGE_REPLAY")
        matched=clean.copy()
        inputs=[]
        for _,wcs,image,dq in visits:
            x,y=wcs.world_to_pixel(sky)
            finite=np.isfinite(x)&np.isfinite(y)
            ix=np.rint(np.where(finite,x,0)).astype(int)
            iy=np.rint(np.where(finite,y,0)).astype(int)
            inside=finite&(ix>=0)&(iy>=0)&(ix<image.shape[1])&(iy<image.shape[0])
            ix=np.clip(ix,0,image.shape[1]-1)
            iy=np.clip(iy,0,image.shape[0]-1)
            values=image[iy,ix]
            matched&=inside&np.isfinite(values)&(dq[iy,ix]==0)
            inputs.append(values)
        usable=matched.sum(axis=1)>=20
        need(usable.sum()>=100,"MATCHED_FIELD_SUPPORT")
        good=matched[usable]
        inputs=[ps1_values]+inputs
        measurements=np.array([np.array([np.median(row[select]) for row,select in zip(
            values[usable],good,strict=True)]) for values in inputs])
        tags=[row[0] for row in visits]
        _,factors=scale_fn(paths[0],"M20",tools["acquisition"],tags,tools["fits"],np)
        measurements[1:]*=factors[:,None]
        design=tools["plane_basis"](xs[usable],ys[usable])
        controls=np.array([np.median(measurements[1:],axis=0)])
        data=np.vstack((measurements,controls))
        basis_all=np.linalg.lstsq(design,data.T,rcond=None)[0]
        distant_predictions=data-(design@basis_all).T
        x,y=xs[usable],ys[usable]
        quadrant=(x>=np.median(x)).astype(int)+2*(y>=np.median(y)).astype(int)
        need(set(quadrant)==set(range(4)),"FIELD_QUADRANTS")
        held_values=np.zeros_like(data)
        for group in range(4):
            training=quadrant!=group
            need(np.linalg.matrix_rank(design[training])==3,"PLANE_TRAINING_RANK")
            weights=np.linalg.lstsq(design[training],data[:,training].T,rcond=None)[0]
            held_values[:,~training]=data[:,~training]-(design[~training]@weights).T
        cases={}
        series=tags+["medianOfFourZtf"]
        for key,row in base["cases"].items():
            width=int(key.split("/")[-1].removesuffix("px"))
            selected=tools["filament"](x,y,row["centerXY"],width)>=np.exp(-2.)
            observations={}
            for name,panel in (("raw",data),("separateAffineFullField",distant_predictions),
                               ("affinePredictedFromOtherQuadrants",held_values)):
                full=[correlation(np,panel[0,selected],values[selected]) for values in panel[1:]]
                omitted=[]
                for group in range(4):
                    keep=selected&(quadrant!=group)
                    omitted.append(dict(omitted=group,cells=int(keep.sum()),rank={
                        label:correlation(np,panel[0,keep],values[keep])
                        for label,values in zip(series,panel[1:],strict=True)}))
                observations[name]=dict(rank=dict(zip(series,full,strict=True)),leaveOneQuadrantOut=omitted)
            cases[key]=dict(sharedCells=int(selected.sum()),sampleCount=int(good[selected].sum()),scores=observations)
        report.update(commonCells=int(usable.sum()),commonSamples=int(good.sum()),nightIds=tags,cases=cases)

    module_ns={"__name__":"m20_ps1_rank","compare":compare}
    exec(compile(source.replace(SITE,CALL+SITE),str(module),"exec"),module_ns)
    replay=module_ns["main"](root,work)
    need(replay==previous and report,"OPTICAL_COVERAGE_REPLAY")
    return dict(schema="BKL046_M20_PS1_ZTF_MATCHED_RANK_V1",pins=PINS,
                pixelPositionsMatched=True,minimumCommonSamplesPerCell=20,
                independentAbsolutePhotometryQualified=False,scienceClosures=0,nativeExecutions=0,
                data=report)


if __name__=="__main__":
    report=main(Path(sys.argv[1]),Path(sys.argv[2]))
    with Path(sys.argv[3]).open("xb") as stream:
        stream.write((json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode())
    for key,value in report["data"]["cases"].items():
        print(key,value["sharedCells"],[a["rank"]["medianOfFourZtf"] for a in value["scores"].values()])
