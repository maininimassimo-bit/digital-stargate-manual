"""Compare M20 optical morphology on native SHASSA H-alpha pixel support."""
from hashlib import sha256
from io import BytesIO
from itertools import combinations
import json
from pathlib import Path
import sys


SOURCE="BKL046-ZTF-M20-PS1-Contrasti-Appaiati-20261207"
SHASSA="BKL046-M8-M20-SHASSA-riferimento-v1/153.sm.fits.gz"
PINS={
    "driver":"6eb236692ef9a14a1fcce4790efa6cb87b1e703de15b4c44538772306e4f8752",
    "report":"6cc4f489868c8ed49371f63c01ff438e5f17e34e889f71dc86e4161c77226fb2",
    "ha":"8441f1c58a9b5fef062a6475a2a0b4b420e44df521ca0c3a46e78d75651c019f",
}
SITE='        controls=np.array([np.median(measurements[1:],axis=0)])'
CALL='        compare_ha(np,tools,base,xs[usable],ys[usable],sky[usable,12],measurements)\n'


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def pinned(path,key):
    raw=path.read_bytes()
    need(sha256(raw).hexdigest()==PINS[key],"SOURCE_PIN:"+key)
    return raw


def main(root,work):
    model=root/SOURCE
    script=model/"confronta.py"
    source=pinned(script,"driver").decode("utf-8-sig")
    previous=json.loads(pinned(model/"riscontro.json","report"))
    need(source.count(SITE)==1,"SHASSA_COMPARE_SITE")
    output={}

    def compare_ha(np,tools,base,xs,ys,sky,measurements):
        import gzip
        fits=tools["fits"]
        wcs=tools["WCS"]
        with fits.open(BytesIO(gzip.decompress(pinned(root/SHASSA,"ha")))) as hdus:
            hdr=hdus[0].header
            need(hdr["BUNIT"]=="dR","SHASSA_UNITS")
            image=hdus[0].data.astype(float)
            xx,yy=wcs(hdr,fix=False).celestial.world_to_pixel(sky)
        slots={}
        for i,(x,y) in enumerate(zip(xx,yy,strict=True)):
            if not np.isfinite([x,y]).all():
                continue
            px,py=round(x),round(y)
            if 0<=px<image.shape[1] and 0<=py<image.shape[0] and np.isfinite(image[py,px]):
                slots.setdefault((px,py),[]).append(i)
        need(len(slots)>=60 and measurements.shape[0]==5,"SHASSA_SUPPORT")
        photometry=[measurements[0],np.median(measurements[1:],axis=0)]
        prepared=[]
        for (i,j),members in sorted(slots.items()):
            prepared.append([np.mean(xs[members]),np.mean(ys[members]),
                             *(np.median(v[members]) for v in photometry),image[j,i]/10,len(members)])
        data=np.asarray(prepared)
        x,y=data[:,0],data[:,1]
        fields=data[:,2:5].T
        basis=tools["plane_basis"](x,y)
        groups=(x>=np.median(x)).astype(int)+2*(y>=np.median(y)).astype(int)
        adjusted=np.empty_like(fields)
        for group in range(4):
            training=groups!=group
            need(np.linalg.matrix_rank(basis[training])==3,"PLANE_RANK")
            weights=np.linalg.lstsq(basis[training],fields[:,training].T,rcond=None)[0]
            adjusted[:,~training]=fields[:,~training]-(basis[~training]@weights).T
        corr=scope["correlation"]
        labels=("PS1-r","ZTF-r","SHASSA-Halpha")
        cases={}
        for name,case in base["cases"].items():
            width=int(name.split("/")[-1].removesuffix("px"))
            selected=tools["filament"](x,y,case["centerXY"],width)>=np.exp(-2.)
            outcomes={}
            for comparison,panel in (("raw",fields),("heldQuadrant",adjusted)):
                scores={}
                for a,b in combinations(range(len(labels)),2):
                    lab=labels[a]+"/"+labels[b]
                    scores[lab]=dict(
                        rank=corr(np,panel[a,selected],panel[b,selected]),
                        afterOmittingQuadrant=[
                            corr(np,panel[a,selected&(groups!=group)],panel[b,selected&(groups!=group)])
                            for group in range(4)
                        ])
                outcomes[comparison]=scores
            cases[name]=dict(shassaPixels=int(selected.sum()),
                             ztfCellsRepresented=int(data[selected,5].sum()),scores=outcomes)
        output.update(shassaPixels=len(slots),opticalCellsRepresented=int(data[:,5].sum()),
                      opticalCellsOffFootprint=int(len(xs)-data[:,5].sum()),cases=cases)
    scope={"__name__":"m20_shassa_morphology","compare_ha":compare_ha}
    exec(compile(source.replace(SITE,CALL+SITE),str(script),"exec"),scope)
    replay=scope["main"](root,work)
    need(replay==previous and output,"OPTICAL_REPORT_REPLAY")
    return dict(schema="BKL046_M20_OPTICAL_H_ALPHA_COMMON_RANK_V1",pins=PINS,
                shassaPlate="153",opticalCoaddEstimator="median of four ZTF visits",
                oneSamplePerNativeShassaPixel=True,estimatePlanesOnOtherQuadrants=True,
                absoluteCrossBandFluxQualified=False,nativeExecutions=0,scientificClosures=0,result=output)


if __name__=="__main__":
    report=main(Path(sys.argv[1]),Path(sys.argv[2]))
    with Path(sys.argv[3]).open("xb") as stream:
        stream.write((json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode())
    data=report["result"]
    print(data["shassaPixels"],data["opticalCellsRepresented"])
    for key,value in data["cases"].items():
        print(key,value["shassaPixels"],{k:r["rank"] for k,r in value["scores"]["heldQuadrant"].items()})
