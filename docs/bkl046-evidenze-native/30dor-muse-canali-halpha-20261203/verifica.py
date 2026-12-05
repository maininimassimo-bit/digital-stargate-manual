from hashlib import file_digest,sha256
import json
from pathlib import Path
import sys


def main():
    directory,runtime,archive=map(Path,sys.argv[1:])
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy.io import fits

    folder=archive/"BKL046-30Dor-MUSE-cubo-ESO-20261203"
    manifest_raw=(folder/"ingressi.json").read_bytes()
    prior_raw=(folder/"riscontro.json").read_bytes()
    if sha256(manifest_raw).hexdigest()!="f5ae987a32d14a50a97465830be18be4b1fd1097edb6bbba9f3200a02916cc3e" or sha256(prior_raw).hexdigest()!="a7e6a4e3f35bfe8caf20e24a3b512e8798484a202551790875e00f65a7bf543d":
        raise ValueError("MUSE input manifest differs")
    manifest=json.loads(manifest_raw)
    prior=json.loads(prior_raw)
    cube=folder/manifest["name"]
    with cube.open("rb") as stream:
        if cube.stat().st_size!=manifest["bytes"] or file_digest(stream,"sha256").hexdigest()!=manifest["sha256"]:
            raise ValueError("MUSE cube differs")
    reports=[]
    with fits.open(cube,memmap=True,lazy_load_hdus=False) as hdus:
        data,stat=hdus["DATA"],hdus["STAT"]
        h=data.header
        if hdus[0].header["SPECSYS"]!="BARYCENT" or h["CTYPE3"]!="AWAV" or stat.shape!=data.shape:
            raise ValueError("Unexpected MUSE coordinates")
        step=h["CD3_3"]
        full=h["CRVAL3"]+(np.arange(data.shape[0])+1-h["CRPIX3"])*step
        def read_patch(x,y,channels):
            sl=slice(int(channels[0]),int(channels[-1])+1)
            key=sl,slice(y-2,y+3),slice(x-2,x+3)
            return tuple(np.asarray(ext.data[key],float).reshape(-1,25) for ext in (data,stat))
        for row in prior["rows"]:
            x,y=row["musePixel"]
            reference=row["fits"]["n6583"]
            if reference["status"]!="MEASURED":
                raise ValueError("No spectral reference at fixed patch")
            center=6562.80*(1+reference["barycentricVelocityKmS"]/299792.458)
            ids=np.flatnonzero(np.abs(full-center)<=10)
            dx=full[ids]-center
            raw,var=read_patch(x,y,ids)
            valid=np.isfinite(raw)&np.isfinite(var)&(var>0)
            side=(np.abs(dx)>=6)&(np.abs(dx)<=10)
            common=valid.all(axis=0)
            if np.count_nonzero(common)<5 or np.count_nonzero(side& (dx<0))<2 or np.count_nonzero(side&(dx>0))<2:
                reports.append(dict(pixel=[x,y],status="INSUFFICIENT_COMMON_CHANNELS",
                                    spaxels=int(common.sum()),validSpaxelsByChannel=valid.sum(axis=1).tolist(),
                                    wavelength=full[ids].tolist()))
                print([x,y],"INSUFFICIENT_COMMON_CHANNELS",int(common.sum()))
                continue
            basis=np.column_stack([np.ones(len(dx)),dx])
            observed=raw[:,common]
            design=basis[side]
            coef=np.linalg.lstsq(design,observed[side],rcond=None)[0]
            residual=observed-basis@coef
            totals=residual.sum(axis=1)
            widths=[]
            for width in (2.5,3.75,5.0):
                inside=np.abs(dx)<=width
                per_pixel=residual[inside].sum(axis=0)*step
                total=float(per_pixel.sum())
                peak=float(np.max(np.abs(per_pixel)))
                widths.append(dict(halfWidthAngstrom=width,flux=total,channels=int(inside.sum()),
                                   positiveSpaxels=int((per_pixel>0).sum()),negativeSpaxels=int((per_pixel<0).sum()),
                                   maxAbsSpaxelFraction=peak/max(1e-300,float(np.abs(per_pixel).sum())),
                                   leaveOneSpaxelOutRange=[float(total-per_pixel.max()),float(total-per_pixel.min())]))
            core=(abs(dx)<=1.25)
            wings=(abs(dx)>1.25)&(abs(dx)<=3.75)
            packet=dict(pixel=[x,y],n6583VelocityKmS=reference["barycentricVelocityKmS"],spaxels=int(common.sum()),
                        wavelength=full[ids].tolist(),summedResidual=totals.tolist(),
                        negativeSpaxelsByChannel=(residual<0).sum(axis=1).tolist(),
                        coreIntegral=float(totals[core].sum()*step),wingIntegral=float(totals[wings].sum()*step),
                        windows=widths)
            reports.append(packet)
            print(packet["pixel"],packet["spaxels"],round(packet["coreIntegral"]),round(packet["wingIntegral"]),
                  [(round(r["flux"]),r["positiveSpaxels"],r["negativeSpaxels"]) for r in widths])
    result=dict(schema="BKL046_30DOR_MUSE_HALPHA_CHANNEL_DIAGNOSTIC_V1",cubeSha256=manifest["sha256"],
                continuumSidebandAngstrom=[6,10],referenceLine="NII_6583",rows=reports,
                uncertaintyQualified=False,nativeExecutions=0)
    with (directory/"riscontro.json").open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()
