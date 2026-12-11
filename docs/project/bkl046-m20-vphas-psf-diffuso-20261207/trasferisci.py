"""Transfer the held stellar VPHAS+ PSF kernels to a frozen diffuse support."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from textwrap import indent


HERE=Path(__file__).resolve().parent
DRIVER="BKL046-M20-VPHAS-Colore-i-20261207/confronta.py"
PARENT="BKL046-M20-VPHAS-Colore-i-20261207/riscontro.json"
STARS="BKL046-M20-VPHAS-PSF-20261207/riscontro.json"
PINS={
    DRIVER:"c998b3fcc02e487ccf7ca7cbc112b7ae0ec1531456988f56428064d3cd1435c6",
    PARENT:"c8ec5416ac5f730a6b1a1618cf8835eaf9aa153c112190bac294689f9a575250",
    STARS:"2b1dd9226704bc130237bb8353966d7c1259d50bceec9e8258bebfd789a59827",
    "protocollo.json":"c3caa01b82f07d6013684c48e7c90e76c0bcd24fddad02500942c1ca44f6a2d7",
}


def need(condition,reason):
    if not condition:
        raise ValueError(reason)


def pinned(base,name):
    raw=(base/name).read_bytes()
    need(sha256(raw).hexdigest()==PINS[name],"SOURCE:"+name)
    return raw


def main(root,work,assets):
    protocol=json.loads(pinned(HERE,"protocollo.json"))
    previous=json.loads(pinned(root,PARENT))
    stars=json.loads(pinned(root,STARS))
    need(stars["result"]["testedFolds"]==14 and not stars["diffusePsfTransferQualified"],"STELLAR_TRAINING_SCOPE")
    source=pinned(root,DRIVER).decode("utf-8-sig")
    evidence={}

    def convolve_samples(np, image, conf, ix, iy, band, ccd):
        ysize,xsize=image.shape
        data=np.full(ix.shape,np.nan)
        clean=np.zeros(ix.shape,dtype=bool)
        if ccd not in kernels:
            return data,clean
        spacing=kernels[ccd]
        rad=spacing["maskRadius"]
        inside=(ix>=rad)&(iy>=rad)&(ix<xsize-rad)&(iy<ysize-rad)
        x,y=ix[inside],iy[inside]
        valid=np.ones(len(x),dtype=bool)
        for dx in range(-rad,rad+1):
            for dy in range(-rad,rad+1):
                valid &= np.isfinite(image[y+dy,x+dx]) & (conf[y+dy,x+dx]>=90)
        clean[inside]=valid
        x,y=ix[clean],iy[clean]
        sigma=spacing["kernelSigmaPixels"][band]
        if sigma <= 1e-10:
            data[clean]=image[y,x]
        else:
            width=int(np.ceil(4*sigma))
            offsets=np.arange(-width,width+1)
            weight=np.exp(-.5*(offsets/sigma)**2)
            weight/=weight.sum()
            blended=np.zeros(len(x),dtype=float)
            for dx,w_x in zip(offsets,weight,strict=True):
                for dy,w_y in zip(offsets,weight,strict=True):
                    blended+=w_x*w_y*image[y+dy,x+dx]
            data[clean]=blended
        return data,clean

    from math import ceil,sqrt
    kernels={}
    for ccd,report in stars["result"]["ccd"].items():
        if report["status"]!="MEASURED":
            continue
        bands=("ha","r","i")
        widths={band:sum(f["trainingWidthsPixels"][band] for f in report["folds"])/len(report["folds"])
                for band in bands}
        target=max(widths.values())
        sigma={band:sqrt(max(0.,target**2-width**2)) for band,width in widths.items()}
        kernels[int(ccd)]=dict(trainingWidthsPixels=widths,targetSigmaPixels=target,
                               kernelSigmaPixels=sigma,maskRadius=max(ceil(4*q) for q in sigma.values()))
    need(set(kernels)=={86,87,88,93,94,95,96},"VALIDATED_CCD_KERNEL_ROSTER")

    def adapt_pixels(current):
        def replace(old,new):
            nonlocal current
            need(current.count(old)==1,"PIXEL_HOOK:"+old)
            current=current.replace(old,new)
        replace("                summary = {}",
                "                summary = {}\n                matched = np.full(clean.shape,np.nan)\n                kernel_valid = np.zeros(clean.shape,dtype=bool)")
        replace("                    flux[inside] = full_array[iy[inside], ix[inside]]",
                """                    flux[inside] = full_array[iy[inside], ix[inside]]
                    values, local_valid = psf_convolve(np,full_array,ancillary.data,ix[inside],iy[inside],tag,int(ext.name.split("#")[1]))
                    matched[inside] = values
                    kernel_valid[inside] = local_valid""")
        replace("detectors=summary)", "detectors=summary,matched=matched,kernelValid=kernel_valid)")
        return current

    start=source.index("        usable=selected.sum(axis=1)>=20")
    end=source.index("\n    def swap",start)
    body=source[start:end]
    body=body.replace("        usable=selected.sum(axis=1)>=20\n","",1)
    body=body.replace('        need(800 <= int(usable.sum()) <= previous["result"]["quality"]["90"]["strictZtfAndPs1Cells"],"TRIPLET_SUPPORT")\n',"",1)
    body=body.replace('photometry=[average(entry["flux"]) for entry in (ha,red,i_band)]',
                      'photometry=[average(entry[band_key]) for entry in (ha,red,i_band)]')
    body=body.replace("        result.update(","        return dict(",1)
    prefix="        def evaluate(selected,usable,band_key):\n"
    after="""
        base_usable=selected.sum(axis=1)>=20
        result.update(evaluate(selected,base_usable,"flux"))
        common=selected & ha["kernelValid"] & red["kernelValid"] & i_band["kernelValid"]
        usable=common.sum(axis=1)>=20
        transfer_results.update(native=evaluate(common,usable,"flux"),
                                commonPsf=evaluate(common,usable,"matched"),
                                originalCells=int(base_usable.sum()),
                                sampleCount=int(common[usable].sum()),
                                rejectedSamples=int((selected & ~common).sum()))
"""
    source=source[:start]+prefix+indent(body,"    ")+after+source[end:]
    creation='    scope=dict(__name__="m20_vphas_i",compare_bands=compare,i_pins={k:v for k,v in PINS.items() if k.startswith("i")})'
    need(source.count(creation)==1,"INNER_SCOPE")
    source=source.replace(creation,'    source=adapt_pixels(source)\n'+creation[:-1]+',psf_convolve=psf_convolve)')
    scope=dict(__name__="m20_vphas_diffuse_psf",__file__=str(root/DRIVER),
               transfer_results=evidence,psf_convolve=convolve_samples,adapt_pixels=adapt_pixels)
    exec(compile(source,str(root/DRIVER),"exec"),scope)
    actual=scope["main"](root,work,assets)
    need(actual==previous and evidence["native"]["threeBandCells"]==evidence["commonPsf"]["threeBandCells"]
         and evidence["native"]["shassaPixels"]==evidence["commonPsf"]["shassaPixels"]
         and set(evidence["native"]["cases"])==set(evidence["commonPsf"]["cases"]),"MATCHED_SUPPORT_OR_BASELINE_REPLAY")
    return dict(schema="BKL046_M20_VPHAS_DIFFUSE_PSF_TRANSFER_V1",pins=PINS,protocol=protocol,
                kernels=kernels,result=evidence, exactPsfTransferToZtfOrShassaQualified=False,
                calibratedDiffuseContinuum=False,scientificClosures=0,nativeExecutions=0)


if __name__=="__main__":
    report=main(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]))
    with Path(sys.argv[4]).open("x",encoding="utf-8",newline="\n") as stream:
        json.dump(report,stream,sort_keys=True,indent=2,allow_nan=False)
        stream.write("\n")
