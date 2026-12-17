"""Measure compression-adjusted raw ZTF noise and the contemporaneous overscan."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent/"BKL046-ZTF-M20-Raw-Controlli-20261207"
INPUTS = "376e32f19ac1a2a062c629d1166d2967ac3b7020211a192d145ae22cec3e121b"
LOADER = "808793b4196d699a3b3b7c42feA4471fec553d07d344738090391270d8c01c0a".lower()
MAD_SCALE = 1.482602218505602
TILE = 256
START, STOP = 128,2944


def check(condition,message):
    if not condition:
        raise ValueError(message)


def digest(content):
    return sha256(content).hexdigest()


def read(path,sha):
    raw = path.read_bytes()
    check(digest(raw)==sha,f"Input changed: {path.name}")
    return raw


def noise_values(image,axis,np):
    # Disjoint adjacent pairs avoid reusing pixels. MAD reduces the effect of sources.
    y,x=(image[...,1::2,:],image[...,::2,:]) if axis==-2 else (image[...,1::2],image[...,::2])
    delta=y-x
    center=np.median(delta,axis=(-2,-1),keepdims=True)
    spread=np.median(np.abs(delta-center),axis=(-2,-1))
    return (MAD_SCALE*spread)**2/2


def tile_view(data):
    side=STOP-START
    bins=side//TILE
    return data[START:STOP,START:STOP].reshape(bins,TILE,bins,TILE).transpose(0,2,1,3)


def step_and_gain(raw,fits,np):
    values=[]
    with fits.open(BytesIO(raw),memmap=False,disable_image_compression=True) as images:
        for index in (1,5):
            item=images[index]
            h=item.header
            check(h["ZQUANTIZ"]=="SUBTRACTIVE_DITHER_1" and h["ZCMPTYPE"]=="RICE_1"
                  and h["ZBITPIX"]==-32 and h["ZTILE1"]==h["ZNAXIS1"]
                  and h["ZTILE2"]==h["ZNAXIS2"] and len(item.data)==1,
                  "Compression differs from one dithered tile")
            step=float(item.data["ZSCALE"][0])
            gain=float(h["GAIN"])
            check(np.isfinite([step,gain]).all() and step>0 and gain>0,"Invalid gain or compression step")
            values.append((step,gain))
    check(values[0][1]==values[1][1],"Readout gains differ")
    return values[0][0],values[1][0],values[0][1]


def measure(image,strip,raw_step,strip_step,gain,np):
    rows=np.median(strip,axis=1)
    centered=image.astype(float)-rows[:,None]
    signal=np.median(tile_view(centered),axis=(-2,-1)).ravel()
    read_strips=strip[START:STOP,5:25].astype(float)
    if (read_strips.shape[0]%2 or read_strips.shape[1]%2):
        raise ValueError("Overscan pairing grid differs")
    instruments={}
    for axis,label in ((-1,"horizontal"),(-2,"vertical")):
        # Use the per-image quantization-noise model, with the unadjusted values retained.
        raw_tiles=None
        if axis==-1:
            raw_tiles=tile_view(image.astype(float))
            overscan=read_strips
        else:
            raw_tiles=tile_view(centered)
            # Do not estimate overscan noise after subtracting the same strip's row median.
            overscan=read_strips
        raw_variance=noise_values(raw_tiles,axis,np).ravel()
        read_variance=float(noise_values(overscan,axis,np))
        corrected=raw_variance-raw_step**2/12
        electronic=read_variance-strip_step**2/12
        check(np.all(corrected>0) and electronic>0,"Nonpositive estimated noise variance")
        instruments[label]=dict(rawVariance=raw_variance,corrected=corrected,electronic=electronic,
                                readVariance=read_variance,signal=signal)
    row_control=read_strips-np.median(strip[START:STOP],axis=1)[:,None]
    read_diagnostics=dict(
        horizontalFullStrip=float(noise_values(strip[START:STOP].astype(float),-1,np)),
        verticalCenteredStrip=float(noise_values(row_control,-2,np)))
    return (dict(gainElectronsPerDn=gain,imageQuantizationStepDn=raw_step,overscanQuantizationStepDn=strip_step,
                 imageQuantizationVarianceDn2=raw_step**2/12,overscanQuantizationVarianceDn2=strip_step**2/12,
                 medianSignalDn=float(np.median(signal)),
                 orientation={axis:dict(medianUnadjustedImageVarianceDn2=float(np.median(value["rawVariance"])),
                                      medianAdjustedImageVarianceDn2=float(np.median(value["corrected"])),
                                      adjustedOverscanVarianceDn2=value["electronic"],
                                      measuredOverscanVarianceDn2=value["readVariance"])
                              for axis,value in instruments.items()},
                 overscanSensitivityDn2=read_diagnostics),instruments)


def comparison(bright,quiet,bright_meta,quiet_meta,np):
    result={}
    for axis in bright:
        a,b=bright[axis],quiet[axis]
        science_delta=a["corrected"]-b["corrected"]
        read_delta=a["electronic"]-b["electronic"]
        signal_delta=a["signal"]/bright_meta["gainElectronsPerDn"]-b["signal"]/quiet_meta["gainElectronsPerDn"]
        residual_delta=science_delta-read_delta
        check(np.all(signal_delta>0),"Model comparison includes nonpositive signal change")
        result[axis]=dict(
            imageVarianceIncreaseP10P50P90Dn2=np.percentile(science_delta,[10,50,90]).tolist(),
            estimatedElectronicVarianceIncreaseDn2=read_delta,
            excessAboveElectronicP10P50P90Dn2=np.percentile(residual_delta,[10,50,90]).tolist(),
            expectedShotVarianceIncreaseP10P50P90Dn2=np.percentile(signal_delta,[10,50,90]).tolist(),
            excessToExpectedShotRatioP10P50P90=np.percentile(residual_delta/signal_delta,[10,50,90]).tolist(),
            cellsWithPositiveExcess=int(np.count_nonzero(residual_delta>0)),
            tiles=len(science_delta))
    return result


def self_test(np):
    rng=np.random.default_rng(460571)
    sample=rng.normal(0,5,(800,800))
    for axis in (-1,-2):
        value=noise_values(sample,axis,np)
        check(abs(value-25)<.5,"Synthetic variance reference differs")
        check(abs(value-noise_values(sample+500,axis,np))<1e-10,"Additive offset changes estimator")


def main(output,fits,np):
    src=read(BASE/"misura.py",LOADER)
    check(src.startswith(b'"""Compare complete raw'),"Unexpected loader source")
    api=runpy.run_path(str(BASE/"misura.py"))
    inputs=json.loads(read(BASE/"inputs.json",INPUTS))["raw"]
    check([(r["ref"],r["ccd"]) for r in inputs]==[(r,c) for r in api["IDS"] for c in api["CCDS"]],
          "Input roster differs")
    self_test(np)
    all_values,all_meta={},{}
    for item in inputs:
        key=(item["ref"],item["ccd"])
        raw=read(api["paths"](*key),item["sha256"])
        check(len(raw)==item["bytes"],"Raw size differs")
        jd,amp,image,strip=api["read_quadrant"](raw,*key,fits,np)
        check(jd==item["obsjd"] and amp==item["amplifier"],"Readout identity differs")
        i,s,g=step_and_gain(raw,fits,np)
        meta,values=measure(image,strip,i,s,g,np)
        all_meta[key]=meta
        all_values[key]=values
    observations=[dict(exposure=ref,ccd=ccd,**meta) for (ref,ccd),meta in all_meta.items()]
    comparisons=[]
    for ccd in api["CCDS"]:
        bright=api["IDS"][1],ccd
        for ref in (api["IDS"][0],*api["IDS"][2:]):
            quiet=ref,ccd
            comparisons.append(dict(ccd=ccd,control=ref,orientation=comparison(all_values[bright],all_values[quiet],
                                                                              all_meta[bright],all_meta[quiet],np)))
    result=dict(schema="BKL046_ZTF_RAW_NOISE_OVERSCAN_COMPARISON_V1",inputManifestSha256=INPUTS,
                rawLoaderSha256=LOADER,observations=observations,comparisons=comparisons,
                assumptions=["The dithered quantization variance ZSCALE^2/12 is an approximation.",
                             "The MAD estimator is converted to equivalent Gaussian variance; no DQ mask, PSF matching or sky reprojection.",
                             "Shot model uses the nominal gain in the header and the overscan-subtracted level.",
                             "Overscan estimates serial electronics and may not capture spatially varying noise in illuminated pixels."],
                physicalCauseEstablished=False,scientificClosures=0,nativeExecutions=0)
    with output.open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(result,writer,sort_keys=True,indent=2,allow_nan=False)
        writer.write("\n")


if __name__=="__main__":
    sys.path.insert(0,str(HERE.parent/"BKL046-ACS-WFC-runtime-7.2.0"))
    import numpy as np
    import astropy
    from astropy.io import fits
    check(np.__version__=="2.3.5" and astropy.__version__=="7.2.0","Scientific runtime differs")
    main(Path(sys.argv[1]),fits,np)
