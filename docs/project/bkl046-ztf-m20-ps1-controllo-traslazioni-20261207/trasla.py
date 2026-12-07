"""Compare exact WCS alignment to fixed translations on one shared M20 support."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


SOURCE="BKL046-ZTF-M20-Riferimenti-r-Inventario-20261207"
PINS={
    "coverageProgram":"4a7f164a0f614ac9ff94d1f59df9f7e9df3d9b2bd3f764975b86ff1ebe1ae8cd",
    "coverageReport":"4005c2fbcef80362a07be01a6cb4b275c86d4c02c9aeb7a2001887a734cfd1c6",
    "correlation":"6eb236692ef9a14a1fcce4790efa6cb87b1e703de15b4c44538772306e4f8752",
    "scales":"59fb95288386371cad68f71a4d7beca619b1e3a7ccd5f6e1db892a4d4357cc5a",
}
SITE='        coverage={}'
CALL='        shifted_control(np,tools,visits,env,paths,base,anchor,xs,ys,xv,yv,sky,clean,image,weight,projections,full_map,wcs(masks[0].header).celestial)\n'
SHIFTS=((0,0),)+tuple(pair for d in (32,64,96) for pair in ((d,0),(-d,0),(0,d),(0,-d)))


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def pinned(path,key):
    raw=path.read_bytes()
    need(sha256(raw).hexdigest()==PINS[key],"SOURCE_PIN:"+key)
    return raw


def main(root,work):
    model=root/SOURCE
    script=model/"copertura.py"
    source=pinned(script,"coverageProgram").decode("utf-8-sig")
    previous=json.loads(pinned(model/"riscontro.json","coverageReport"))
    need(source.count(SITE)==1,"CONTROL_SITE")
    corr_path=root/"BKL046-ZTF-M20-PS1-Contrasti-Appaiati-20261207"/"confronta.py"
    pinned(corr_path,"correlation")
    corr=runpy.run_path(str(corr_path))["correlation"]
    scale_path=root/"BKL046-ZTF-Fondo-Contrasti-Osservati-20261207"/"contrasti.py"
    pinned(scale_path,"scales")
    scales=runpy.run_path(str(scale_path))["scales"]
    evidence={}

    def shifted_control(np,tools,visits,env,paths,base,anchor,xs,ys,xv,yv,sky,clean,image,weight,projections,
                        full_map,mask_projection):
        position=namespace["positions"]
        support=clean.copy()
        inputs=[]
        for _,wcs,science,dq in visits:
            _,inside,ix,iy=position(np,wcs,sky,science.shape)
            values=science[iy,ix]
            support&=inside&np.isfinite(values)&(dq[iy,ix]==0)
            inputs.append(values)
        shifted=[]
        for dx,dy in SHIFTS:
            away=anchor.pixel_to_world(xs[:,None]+xv.ravel()+dx,ys[:,None]+yv.ravel()+dy)
            _,inside,ix,iy=position(np,projections["stack"],away,image.shape)
            _,full_inside,mx,my=position(np,mask_projection,away,full_map.shape)
            flux=image[iy,ix]
            keep=inside&full_inside&np.isfinite(flux)&np.isfinite(weight[iy,ix])&(weight[iy,ix]>0)&(full_map[my,mx]==0)
            if dx==dy==0:
                need(np.array_equal(keep,clean),"ZERO_SHIFT_REPLAY")
            support&=keep
            shifted.append(flux)
        eligible=support.sum(axis=1)>=20
        need(eligible.sum()>=100,"COMMON_SHIFT_SUPPORT")
        valid=support[eligible]
        matrix=np.array([[np.median(row[good]) for row,good in zip(plane[eligible],valid,strict=True)]
                         for plane in inputs+shifted])
        night_ids=[row[0] for row in visits]
        _,factor=scales(paths[0],"M20",tools["acquisition"],night_ids,tools["fits"],np)
        matrix[:4]*=factor[:,None]
        data=np.vstack((np.median(matrix[:4],axis=0),matrix[4:]))
        x,y=xs[eligible],ys[eligible]
        basis=tools["plane_basis"](x,y)
        quadrant=(x>=np.median(x)).astype(int)+2*(y>=np.median(y)).astype(int)
        adjusted=np.zeros_like(data)
        for group in range(4):
            training=quadrant!=group
            need(np.linalg.matrix_rank(basis[training])==3,"PLANE_RANK")
            coefficients=np.linalg.lstsq(basis[training],data[:,training].T,rcond=None)[0]
            adjusted[:,~training]=data[:,~training]-(basis[~training]@coefficients).T
        cases={}
        for key,row in base["cases"].items():
            width=int(key.split("/")[-1].removesuffix("px"))
            member=tools["filament"](x,y,row["centerXY"],width)>=np.exp(-2.)
            outcomes={}
            for name,panel in (("raw",data),("heldQuadrant",adjusted)):
                scores=[dict(dx=dx,dy=dy,rank=corr(np,panel[0,member],variant[member]))
                        for (dx,dy),variant in zip(SHIFTS,panel[1:],strict=True)]
                zero=scores[0]["rank"]
                competing=[row for row in scores[1:] if row["rank"] is not None]
                outcomes[name]=dict(aligned=zero,betterTranslations=sum(row["rank"]>zero+1e-12
                        for row in competing) if zero is not None else None,
                        bestTranslation=max(competing,key=lambda row:row["rank"]) if competing else None,
                        scores=scores)
            cases[key]=dict(cells=int(member.sum()),coordinatesTested=len(SHIFTS),
                            sampleCount=int(valid[member].sum()),scores=outcomes)
        evidence.update(commonCells=int(eligible.sum()),commonSamples=int(valid.sum()),cases=cases)
    namespace={"__name__":"m20_ps1_shift","shifted_control":shifted_control}
    exec(compile(source.replace(SITE,CALL+SITE),str(script),"exec"),namespace)
    replay=namespace["main"](root,work)
    need(replay==previous and evidence,"COVERAGE_REPLAY")
    return dict(schema="BKL046_M20_PS1_OFFSET_CONTROL_V1",pins=PINS,
                shiftedPS1Only=True,identicalSupportForEveryShift=True,
                sensitivityNotRandomizedSignificance=True,minimumCommonSamples=20,
                nativeExecutions=0,scientificClosures=0,evidence=evidence)


if __name__=="__main__":
    report=main(Path(sys.argv[1]),Path(sys.argv[2]))
    with Path(sys.argv[3]).open("xb") as stream:
        stream.write((json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode())
    print(report["evidence"]["commonCells"])
    for key,value in report["evidence"]["cases"].items():
        measured=value["scores"]["heldQuadrant"]
        print(key,value["cells"],measured["aligned"],measured["betterTranslations"],measured["bestTranslation"])
