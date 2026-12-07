"""Compare M20 on contemporaneous VPHAS+ H-alpha/r/i with matched detector support."""
import gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import runpy
import sys


HERE=Path(__file__).resolve().parent
DRIVER="BKL046-ZTF-M20-VPHAS-Pixel-20261207/verifica.py"
PREVIOUS="BKL046-ZTF-M20-VPHAS-Pixel-20261207/riscontro.json"
SCALES="BKL046-ZTF-Fondo-Contrasti-Osservati-20261207/contrasti.py"
MATCHED="BKL046-ZTF-M20-PS1-Contrasti-Appaiati-20261207/confronta.py"
SHASSA="BKL046-M8-M20-SHASSA-riferimento-v1/153.sm.fits.gz"
PINS={
    DRIVER:"92568e50aad54801f44dae6884c639cdc0172d8ee74952b974afd48794dc7e74",
    PREVIOUS:"bc5ed7b809200b49cec7ee192075c795c66d2171304ad81a64715078884a17f8",
    SCALES:"59fb95288386371cad68f71a4d7beca619b1e3a7ccd5f6e1db892a4d4357cc5a",
    MATCHED:"6eb236692ef9a14a1fcce4790efa6cb87b1e703de15b4c44538772306e4f8752",
    SHASSA:"8441f1c58a9b5fef062a6475a2a0b4b420e44df521ca0c3a46e78d75651c019f",
    "i-full.fz":"bad5cfc21589326a09b965203bcf5f234446a3c41210dc561041ecab52183193",
    "i-weight.fz":"8558c3f77153d0c5c6e8162716bfedd4f9bd3904b6adb9d7811fa89c42b35e45",
    "i.fits":"730cfe5b7d6c0efeee90b81460fe76d17e802f3ff34d681a57fdced9b12ebfb9",
}


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def pinned(base,name):
    path=base/name
    need(sha256(path.read_bytes()).hexdigest()==PINS[name],"SOURCE:"+name)
    return path


def main(root,work,assets):
    driver=pinned(root,DRIVER)
    source=driver.read_text(encoding="utf-8-sig")
    previous=json.loads(pinned(root,PREVIOUS).read_bytes())
    scales=runpy.run_path(str(pinned(root,SCALES)))["scales"]
    corr=runpy.run_path(str(pinned(root,MATCHED)))["correlation"]
    result={}

    def compare(np,tools,base,xs,ys,sky,clean,visits,ha,red,i_band,finite,ztf,positions):
        selected=clean & ztf & finite & i_band["found"] & np.isfinite(i_band["flux"])
        selected &= (ha["chip"]==red["chip"]) & (red["chip"]==i_band["chip"])
        selected &= (ha["confidence"]>=90) & (red["confidence"]>=90) & (i_band["confidence"]>=90)
        usable=selected.sum(axis=1)>=20
        good=selected[usable]
        need(800 <= int(usable.sum()) <= previous["result"]["quality"]["90"]["strictZtfAndPs1Cells"],"TRIPLET_SUPPORT")
        tags=[visit[0] for visit in visits]
        _,factors=scales(root/"BKL046-ZTF-Filamenti-Forma-Maschera-20261207/fonti",
                         "M20",tools["acquisition"],tags,tools["fits"],np)
        ztf_values=[]
        for (_,wcs,image,_),factor in zip(visits,factors,strict=True):
            _,_,x,y=positions(np,wcs,sky,image.shape)
            ztf_values.append(image[y,x]*factor)

        def average(values):
            return np.nanmean(np.where(good,values[usable],np.nan),axis=1)

        photometry=[average(entry["flux"]) for entry in (ha,red,i_band)]
        photometry.append(np.mean([average(x) for x in ztf_values],axis=0))
        with tools["fits"].open(BytesIO(gzip.decompress(pinned(root,SHASSA).read_bytes()))) as hdus:
            hdr=hdus[0].header
            need(hdr["BUNIT"]=="dR","SHASSA_UNIT")
            ref=hdus[0].data.astype(float)
            xx,yy=tools["WCS"](hdr,fix=False).celestial.world_to_pixel(sky[usable,12])
        slots={}
        for index,(x,y) in enumerate(zip(xx,yy,strict=True)):
            if np.isfinite([x,y]).all():
                i,j=round(x),round(y)
                if 0<=i<ref.shape[1] and 0<=j<ref.shape[0] and np.isfinite(ref[j,i]):
                    slots.setdefault((i,j),[]).append(index)
        need(len(slots)>=250,"COARSE_SHASSA_SUPPORT")
        data=np.array([[np.mean(xs[usable][m]),np.mean(ys[usable][m]),
                        *(np.mean(values[m]) for values in photometry),ref[j,i]/10]
                       for (i,j),m in sorted(slots.items())])
        x,y=data[:,:2].T
        plane=tools["plane_basis"](x,y)
        groups=(x>=np.median(x)).astype(int)+2*(y>=np.median(y)).astype(int)
        sky_fields=data[:,[2,5,6]]
        panels={}
        coefficients={}
        for label, inputs in (("plane",()),("planeAndR",(3,)),("planeAndI",(4,)),("planeAndRI",(3,4))):
            residual=np.empty_like(sky_fields)
            window=[]
            for group in range(4):
                train=groups!=group
                vectors=[]
                for index in inputs:
                    z=data[:,index]
                    scale=z[train].std()
                    need(scale>0,"PROXY_VARIATION")
                    vectors.append((z-z[train].mean())/scale)
                design=np.column_stack((plane,*vectors))
                need(np.linalg.matrix_rank(design[train])==design.shape[1],"MODEL_RANK")
                coef=np.linalg.lstsq(design[train],sky_fields[train],rcond=None)[0]
                residual[~train]=sky_fields[~train]-design[~train]@coef
                window.append(dict(testQuadrant=group,cells=int((~train).sum()),
                                   narrowBandSse=float(np.sum(residual[~train,0]**2))))
            panels[label]=residual
            coefficients[label]=window
        footprint={}
        fields=("NB659","ZTF-r","SHASSA-Halpha")
        for key,case in base["cases"].items():
            width=int(key.split("/")[-1].removesuffix("px"))
            in_case=tools["filament"](x,y,case["centerXY"],width)>=np.exp(-2.)
            scores={}
            for name,panel in panels.items():
                scores[name]={fields[a]+"/"+fields[b]:
                    dict(rank=corr(np,panel[in_case,a],panel[in_case,b]),
                         omittedQuadrants=[corr(np,panel[in_case & (groups!=g),a],panel[in_case & (groups!=g),b])
                                            for g in range(4)])
                    for a,b in ((0,1),(0,2),(1,2))}
            footprint[key]=dict(shassaPixels=int(in_case.sum()),scores=scores)
        result.update(
            threeBandCells=int(usable.sum()),threeBandSamples=int(good.sum()),shassaPixels=len(slots),
            iDetectors=i_band["detectors"],rawRIRank=corr(np,data[:,3],data[:,4]),cases=footprint,
            unscaledNarrowBandResidualByQuadrant=coefficients,
        )

    def swap(original,replacement):
        nonlocal source
        need(source.count(original)==1,"DRIVER_HOOK:"+original)
        source=source.replace(original,replacement)

    swap('(("ha", "NB_659"), ("r", "r_SDSS"))','(("ha", "NB_659"), ("r", "r_SDSS"), ("i", "i_SDSS"))')
    swap('    result = {}','    result = {}\n    PINS.update(i_pins)')
    hook='        result.update('
    swap(hook,'        compare_bands(np,tools,base,xs,ys,sky,clean,visits,ha,red,samples["i"],finite,ztf,positions)\n'+hook)
    scope=dict(__name__="m20_vphas_i",compare_bands=compare,i_pins={k:v for k,v in PINS.items() if k.startswith("i")})
    exec(compile(source,str(driver),"exec"),scope)
    actual=scope["main"](root,work,assets)
    actual["result"]["detectors"].pop("i")
    for key in ("i-full.fz","i-weight.fz","i.fits"):
        actual["pins"].pop(key)
    need(actual==previous and len(result["cases"])==6,"TWO_BAND_PARENT_REPLAY")
    return dict(schema="BKL046_M20_VPHAS_HARI_HELD_QUADRANT_V1",pins=PINS,result=result,
                photometricContinuumQualified=False, exactAngularResponseMatched=False,
                sameNightObservingSequence=True,
                scientificClosures=0,nativeExecutions=0)


if __name__=="__main__":
    report=main(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]))
    with Path(sys.argv[4]).open("x",encoding="utf-8",newline="\n") as stream:
        json.dump(report,stream,sort_keys=True,indent=2,allow_nan=False)
        stream.write("\n")
