from hashlib import file_digest
from itertools import combinations
import json
from math import log,log10
from pathlib import Path
from runpy import run_path
from statistics import median,quantiles
import sys

base=Path(__file__).resolve().parent
archive=Path(r"O:\BKL046-WFC3-EE-ammassi-v1")
lib=run_path(r"O:\BKL046-ACS17979-visite-riuscite-v1\verifica-carica-17979.py")
np,fits=lib["np"],lib["fits"]
colors=("F438W-F606W","F606W-F814W","F438W-F814W")

def pinned(path,expected):
    with path.open("rb") as f:
        assert file_digest(f,"sha256").hexdigest()==expected,path
    return path

def json_pin(path,expected):
    return json.loads(pinned(path,expected).read_bytes().decode("utf-8-sig"))

def build_images(selected,metadata,acquisition):
    sources={item["file"]:item["sha256"] for row in acquisition["records"] for item in row["entries"]}
    pams={int(chip):fits.getdata(pinned(archive/f"UVIS{chip}wfc3_map.fits",digest))
          for chip,digest in metadata["pam"].items()}
    result={}
    for row in selected["rows"]:
        band=row["filters"]
        leaf=row["obs_id"]+"_flc.fits"
        with fits.open(pinned(archive/"source"/leaf,sources[leaf]),memmap=False) as image:
            assert image[0].header["FILTER"]==band and image[0].header["TARGNAME"]=="47TUC"
            for sci in (h for h in image if h.name=="SCI"):
                chip,extension=sci.header["CCDCHIP"],sci.header["EXTVER"]
                ox,oy=(abs(float(sci.header[key])) for key in ("LTV1","LTV2"))
                assert ox==int(ox) and oy==int(oy)
                ox,oy=int(ox),int(oy)
                height,width=sci.shape
                pam=pams[chip][oy:oy+height,ox:ox+width]
                assert pam.shape==sci.shape
                result[chip,band]=(sci.data,image["ERR",extension].data,image["DQ",extension].data,pam)
    assert len(result)==6
    return result

def evaluate_kernel(radius_squared,params,kind):
    if kind=="gaussian":
        width=params[:,0,None,None]
        return np.exp(-4*log(2)*radius_squared[None,:,:]/(width*width)).mean(axis=2)
    fw,beta=params[:,0,None,None],params[:,1,None,None]
    alpha2=(fw/(2*np.sqrt(2**(1/beta)-1)))**2
    return ((1+radius_squared[None,:,:]/alpha2)**(-beta)).mean(axis=2)

def fit_shapes(frame,err,dq,pam,measurement,sky_range,plan):
    cx,cy=measurement["centroid"]
    px,py=measurement["peak"]
    radius=24
    y,x=np.mgrid[py-radius:py+radius+1,px-radius:px+radius+1]
    x=x-cx
    y=y-cy
    patch=np.s_[py-radius:py+radius+1,px-radius:px+radius+1]
    data=frame[patch]*pam[patch]
    sigma=err[patch]*pam[patch]
    valid=(dq[patch]==0)&np.isfinite(data)&np.isfinite(sigma)&(sigma>0)
    dist=x*x+y*y
    low,high=sky_range
    sky=float(np.median(data[valid&(dist>=low**2)&(dist<=high**2)]))
    aperture=dist<=10**2
    core=dist<=plan["coreRadius"]**2
    assert valid[aperture].all() and core.sum()>30
    for n in (5,10):
        reference=np.sum((data-sky)[dist<=n*n])
        assert abs(reference/measurement["electrons"][str(n)]-1)<1e-10
    sub=(np.arange(plan["quadrature"])+.5)/plan["quadrature"]-.5
    dy,dx=np.meshgrid(sub,sub,indexing="ij")
    dx,dy=dx.reshape(1,-1),dy.reshape(1,-1)
    def r2(mask):
        return (x[mask,None]+dx)**2+(y[mask,None]+dy)**2
    y_fit=(data[core]-sky)/sigma[core]
    result={}
    for kind in ("gaussian","moffat"):
        width=np.linspace(*plan[kind+"Fwhm"])
        params=width[:,None] if kind=="gaussian" else np.array([(w,b) for w in width for b in plan["moffatBeta"]])
        model=evaluate_kernel(r2(core),params,kind)/sigma[core]
        amp=np.maximum(0,(model@y_fit)/np.sum(model*model,axis=1))
        losses=np.sum((model*amp[:,None]-y_fit)**2,axis=1)
        index=int(np.argmin(losses))
        assert amp[index]>0 and np.isfinite(losses[index])
        values=evaluate_kernel(r2(aperture),params[index:index+1],kind)[0]
        ratio=float(values.sum()/values[(dist<=25)[aperture]].sum())
        assert ratio>=1.0
        fit_params=params[index]
        result[kind]=dict(parameters=fit_params.tolist(),ratio=ratio,fitPixels=int(core.sum()),
            weightedResidual=float(losses[index]),fwhmAtEdge=float(fit_params[0]) in (float(width[0]),float(width[-1])),
            betaAtEdge=(kind=="moffat" and float(fit_params[1]) in (plan["moffatBeta"][0],plan["moffatBeta"][-1])))
    return result

def errors(values):
    a=list(map(abs,values))
    return dict(median=median(a),p90=quantiles(a,n=10,method="inclusive")[8],withinTen=sum(v<=10 for v in a))

def main():
    assert sys.argv[1:] in ([],["--verify"])
    path=base/"protocollo.json"
    pin=(base/"protocollo.sha256").read_text().strip()
    plan=json_pin(path,pin)
    nominal=json_pin(archive/"riscontro.json",plan["fieldReportSha256"])
    config=json_pin(archive/"protocollo.json",plan["fieldProtocolSha256"])
    acquisition=json_pin(archive/"acquisizione.json",plan["acquisitionSha256"])
    measure=run_path(str(pinned(archive/"misura.py",plan["fieldMeasureSha256"])))["measure"]
    field,=[row for row in nominal["fields"] if row["target"]=="NGC104"]
    selected,=[row for row in config["selected"] if row["target"]=="NGC104"]
    images=build_images(selected,config,acquisition)
    result={}
    for part in field["chips"]:
        chip=part["chip"]
        rows=[]
        for row in part["sourceRows"]:
            bands={}
            truth={}
            for band,point in row["peaks"].items():
                image,err,dq,pam=images[chip,band]
                derived,status=measure(np,image,err,dq,pam,np.array(point),config)
                assert status=="ACCEPTED" and derived["peak"]==point
                bands[band]=fit_shapes(image,err,dq,pam,derived,config["skyAnnulus"],plan)
                truth[band]=derived["electrons"]["10"]/derived["electrons"]["5"]
            variants=dict(zero=row["observed"],physicalChip=row["errors"]["physicalChip"])
            for blue,red in combinations(config["bands"],2):
                color=f"{blue}-{red}"
                observed=-2500*log10(truth[blue]/truth[red])
                assert abs(observed-row["observed"][color])<1e-10
                for kind in ("gaussian","moffat"):
                    ratio=bands[blue][kind]["ratio"]/bands[red][kind]["ratio"]
                    variants.setdefault(kind,{})[color]=observed+2500*log10(ratio)
            rows.append(dict(peak=row["referencePeak"],fits=bands,residuals=variants))
        assert len(rows)=={1:11,2:12}[chip]
        summary={color:{name:errors([row["residuals"][name][color] for row in rows])
                       for name in ("zero","physicalChip","gaussian","moffat")} for color in colors}
        edges={kind:dict(fwhm=sum(band[kind]["fwhmAtEdge"] for row in rows for band in row["fits"].values()),
            beta=sum(band[kind]["betaAtEdge"] for row in rows for band in row["fits"].values()))
            for kind in ("gaussian","moffat")}
        result[chip]=dict(summary=summary,edgeFits=edges,rows=rows)
    report=dict(protocolSha256=pin,bandFitsPerModel=69,externalSources=23,calibratedPSF=False,
                chips=result,nativeExecutions=0,scientificClosures=0)
    raw=(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    out=base/"riscontro.json"
    if sys.argv[1:]:
        assert out.read_bytes()==raw
    else:
        with out.open("xb") as file:
            file.write(raw)
    print(json.dumps({chip:dict(summary=row["summary"],edges=row["edgeFits"]) for chip,row in result.items()}))

if __name__=="__main__":
    main()
