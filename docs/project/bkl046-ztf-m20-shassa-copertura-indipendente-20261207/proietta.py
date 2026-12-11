"""Check independent SHASSA H-alpha support on the frozen ZTF M20 apertures."""
from hashlib import sha256
from io import BytesIO
import gzip
import json
from pathlib import Path
import sys
import tempfile


PINS={
    "driver":"962c42568a5c6c62d927e0ee57b7cb5d0e6b4013a1a15e97aaFF67f9b2188898".lower(),
    "grid":"f728c040128cf75a15e8c7625157b613472c5d81eb0d63a43472ef7ac1487fb6",
    "morphology":"7e6d286cf6124da4d8bb00443478c1619005104b65c740820215f371902fb687",
    "119":"eab13658077e233337c4ddb2f973a124503ec460205fc7cb49d2df7dbd01114a",
    "153":"8441f1c58a9b5fef062a6475a2a0b4b420e44df521ca0c3a46e78d75651c019f",
}


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def pinned(path,key):
    raw=path.read_bytes()
    need(sha256(raw).hexdigest()==PINS[key],"SOURCE_PIN:"+key)
    return raw


def pixels(np,data,wcs,sky):
    x,y=wcs.world_to_pixel(sky)
    coords=np.stack((x,y),axis=-1)
    result=[]
    for q in coords:
        if not np.isfinite(q).all():
            result.append(None)
            continue
        i,j=map(round,q)
        if not (0<=i<data.shape[1] and 0<=j<data.shape[0]):
            result.append("OUTSIDE")
        elif not np.isfinite(data[j,i]):
            result.append("BLANK")
        else:
            result.append((i,j,float(data[j,i])/10))
    return result


def summarize(np,votes,eligible):
    selected=[sample for sample,use in zip(votes,eligible,strict=True) if use]
    valid=[sample for sample in selected if isinstance(sample,tuple)]
    distinct={(i,j):value for i,j,value in valid}
    return dict(validCells=len(valid),distinctPixels=len(distinct),outsideCells=selected.count("OUTSIDE"),
                blankCells=selected.count("BLANK"),nonfiniteCoordinates=selected.count(None),
                medianRayleigh=float(np.median(list(distinct.values()))) if distinct else None)


def main(root,work):
    original=root/"BKL046-ZTF-Filamenti-Trasferimento-Morfologie-20261207"/"morfologie.py"
    source=pinned(original,"morphology").decode("utf-8-sig")
    grid=root/"BKL046-ZTF-M20-Fondo-Diffuso-Griglia-20261207"
    pinned(grid/"griglia.py","driver")
    reference=json.loads(pinned(grid/"riscontro.json","grid"))
    need(reference["fixedTemplateCentres"] and reference["baseline64Exact"],"GRID_SCOPE")
    ops={"__name__":"m20_external_reference"}
    exec(compile(source,str(original),"exec"),ops)
    names=(
        "BKL046-ZTF-Filamenti-Forma-Maschera-20261207/fonti",
        "BKL046-ZTF-Fondo-Guadagno-Notti-20261207",
        "BKL046-ACS-WFC-runtime-7.2.0",
        "BKL046-ZTF-Filamenti-Iniezione-Pixel-20261207",
        "BKL046-ZTF-Filamenti-Maschera-Da-Altre-Notti-20261207",
        "BKL046-ZTF-Filamenti-Campo-Indipendente-20261207",
        "BKL046-ZTF-Filamenti-Segnale-Spurio-Maschera-20261207",
    )
    paths=[root/name for name in names]
    with tempfile.TemporaryDirectory(dir=work,prefix="m20-shassa-") as directory:
        env=ops["helpers"](*paths,Path(directory))
        np,tools=env["np"],env["tools"]
        fits,wcs=tools["fits"],tools["WCS"]
        maps={}
        for plate in ("119","153"):
            raw=pinned(root/"BKL046-M8-M20-SHASSA-riferimento-v1"/(plate+".sm.fits.gz"),plate)
            with fits.open(BytesIO(gzip.decompress(raw))) as image:
                hdr=image[0].header
                need(hdr["BUNIT"]=="dR" and tuple(hdr[k] for k in ("CTYPE1","CTYPE2"))==("RA---TAN","DEC--TAN"),
                    "REFERENCE_UNIT_OR_WCS")
                maps[plate]=(image[0].data.astype(float),wcs(hdr,fix=False).celestial)
        visits=env["load_field"](paths[0],"M20",tools["acquisition"])
        base=env["env"]["baseline"]["fields"]["M20"]
        need([v[0] for v in visits]==reference["fixedNightRoster"],"NIGHT_ROSTER")
        results={}
        for size in (64,16):
            tools["protocol"]["cellPx"]=size
            x,y,common,_,_=tools["maps"](visits)
            need(len(common)==reference["cells"][str(size)]["commonCells"],"CELL_REPLAY")
            anchor=visits[0][1]
            xs,ys=x[common],y[common]
            sky=anchor.pixel_to_world(xs,ys)
            stack={plate:pixels(np,data,projection,sky) for plate,(data,projection) in maps.items()}
            rows={}
            for key,case in base["cases"].items():
                width=int(key.split("/")[-1].removesuffix("px"))
                included=tools["filament"](xs,ys,case["centerXY"],width)>=np.exp(-2.)
                if size==64:
                    need(int(included.sum())==case["apertureCommonCells"],"APERTURE_REPLAY")
                shared=np.array([use and isinstance(a,tuple) and isinstance(b,tuple) for use,a,b in
                                 zip(included,stack["119"],stack["153"],strict=True)],dtype=bool)
                rows[key]=dict(ztfCells=int(included.sum()),twoPlateCells=int(shared.sum()),
                    fields={plate:dict(footprint=summarize(np,votes,included),
                                       jointFootprint=summarize(np,votes,shared))
                            for plate,votes in stack.items()})
            results[str(size)]=dict(totalZtfCells=len(common),cases=rows)
    return dict(schema="BKL046_M20_ZTF_SHASSA_APERTURE_SUPPORT_V1",pins=PINS,
                independentBand="continuum-subtracted H-alpha",measurement="nearest native SHASSA pixel",
                commonAbsoluteBroadbandTruth=False,fieldFootprints=results,nativeExecutions=0,scientificClosures=0)


if __name__=="__main__":
    report=main(Path(sys.argv[1]),Path(sys.argv[2]))
    with Path(sys.argv[3]).open("xb") as stream:
        stream.write((json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode())
    for size,record in report["fieldFootprints"].items():
        for key,row in record["cases"].items():
            print(size,key,row["ztfCells"],row["twoPlateCells"],
                  [(plate,entry["jointFootprint"]["distinctPixels"],
                    entry["jointFootprint"]["medianRayleigh"]) for plate,entry in row["fields"].items()])
