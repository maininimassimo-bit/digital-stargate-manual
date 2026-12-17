"""Compare the same MUSE samples with Gaussian filtering before WCS resampling."""
from hashlib import sha256
import json
from pathlib import Path
import sys

PIN="edd5d7eecfb90789cc5cad988848466637becd1248f7a37c45abb110ce29b923"


def read(path, expected):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=expected:
        raise ValueError(f"SOURCE_PIN: {path}")
    return data


def maps_before_wcs(np, data, variance, weights, projection, sigma, truncation):
    axes=np.linalg.svd(projection.pixel_scale_matrix,compute_uv=False)*3600
    assert axes[0]/axes[1] < 1.01
    scale=float(np.sqrt(axes[0]*axes[1]))
    pixels=np.arange(-int(np.ceil(truncation*sigma/scale)),int(np.ceil(truncation*sigma/scale))+1)
    radius=int(pixels[-1])
    kernel=np.exp(-0.5*(pixels*scale/sigma)**2)
    kernel/=kernel.sum()
    valid=np.isfinite(data).all(axis=0)&np.isfinite(variance).all(axis=0)&(variance>0).all(axis=0)
    base=weights @ data.reshape(data.shape[0],-1)
    maps=np.where(valid,base.reshape(weights.shape[0],*valid.shape),np.nan)
    horizontal=np.einsum("cyxk,k->cyx",np.lib.stride_tricks.sliding_window_view(maps,len(kernel),axis=2),kernel)
    both=np.einsum("cyxk,k->cyx",np.lib.stride_tricks.sliding_window_view(horizontal,len(kernel),axis=1),kernel)
    padded=np.full_like(maps,np.nan)
    padded[:,radius:-radius,radius:-radius]=both
    effective=float(np.sqrt(np.sum((pixels*scale)**2*kernel)))
    return padded,dict(pixelScaleArcsec=scale,nativeKernelRadiusPixels=radius,realizedSigmaArcsec=effective)


def footprint(centers, xy, radius):
    return {(ix+dx,iy+dy) for i in centers for ix,iy in [tuple(map(int,xy[i]))]
            for dx in range(-radius,radius+2) for dy in range(-radius,radius+2)}


def main(runtime,cubes,baseline,fixed_path,output):
    policy=json.loads(read(Path(__file__).with_name("protocollo.json"),PIN))
    fixed=json.loads(read(fixed_path,policy["fixedReportSha256"]))
    grid=json.loads(read(baseline/"protocollo.json",policy["gridSha256"]))
    curve_doc=json.loads(read(baseline/"segmenti.json",policy["curveSha256"]))
    code=read(baseline/"verifica.py",policy["producerSha256"]).decode()
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy.coordinates import SkyCoord
    from astropy.io import fits
    from astropy.wcs import WCS

    origin=SkyCoord(*grid["originIcrsDegrees"],unit="deg")
    coords=np.arange(-grid["extentArcsec"],grid["extentArcsec"],grid["sampleStepArcsec"])
    x,y=(axis.ravel() for axis in np.meshgrid(coords,coords))
    sky=SkyCoord(lon=x,lat=y,unit="arcsec",frame=origin.skyoffset_frame()).icrs
    assert grid["sampleStepArcsec"]==1 and policy["fixedSigmaArcsec"]==fixed["fixedSigmaArcsec"]
    curve=np.array(curve_doc["curves"]["B"]["points"])
    common=dict(__file__=str(baseline/"verifica.py"),__name__="m8_common")
    exec(compile(code,common["__file__"],"exec"),common)
    patched=code
    for old,new in [
        ('        px, py = projection.world_to_pixel(sky)',
         '        maps, diagnostics = native_maps(np, data.data, var.data, weights, projection, sigma, truncation)\n'
         '        capture.update(diagnostics)\n'
         '        px, py = projection.world_to_pixel(sky)\n'
         '        capture["coordinates"] = np.column_stack((px,py))'),
        ('            patch, variance = data.data[:, iy + dy, ix + dx], var.data[:, iy + dy, ix + dx]\n'
         '            okay = np.isfinite(patch).all(axis=0) & np.isfinite(variance).all(axis=0) & (variance > 0).all(axis=0)',
         '            patch = maps[:, iy + dy, ix + dx]\n'
         '            okay = np.isfinite(patch).all(axis=0)'),
        ('(weights @ patch[:, okay]) * weight[okay]', 'patch[:, okay] * weight[okay]'),
    ]:
        assert patched.count(old)==1,old
        patched=patched.replace(old,new)
    capture={}
    native=dict(common,native_maps=maps_before_wcs,sigma=policy["fixedSigmaArcsec"],
                truncation=policy["nativeKernelTruncationSigma"],capture=capture)
    exec(compile(patched,native["__file__"],"exec"),native)
    inputs={}
    for i,contract in enumerate(common["CUBES"],1):
        inputs[contract[0]]=(np,fits,WCS,cubes/f"MUSE-{i}-6500-6650.fits",contract,sky,curve,grid)
    product=fixed["product"]
    original={key:common["sample_cube"](*args)[0] for key,args in inputs.items()}
    blurred,_=native["sample_cube"](*inputs[product])
    pixel_xy=capture.pop("coordinates")
    radius=capture["nativeKernelRadiusPixels"]
    metrics=common["METRICS"]
    results=[]
    for case in fixed["comparisons"]:
        status=case["status"]
        result={key:value for key,value in case.items() if key not in ("fixed","identity","priorTrainingSelected")}
        if status!="EVALUATED":
            results.append(result)
            continue
        coords_by_block=np.column_stack(((x-case["phaseArcsec"])//policy["blockWidthArcsec"],
                                          (y-case["phaseArcsec"])//policy["blockWidthArcsec"]))
        training=[np.flatnonzero((coords_by_block==cell).all(axis=1)) for cell in case["training"]]
        held=[np.flatnonzero((coords_by_block==cell).all(axis=1)) for cell in case["held"]]
        assert all(len(indices)==4 for indices in training+held)
        train_indices,held_indices=np.concatenate(training),np.concatenate(held)
        assert np.isfinite(pixel_xy[np.r_[train_indices,held_indices]]).all()
        wcs_floor=np.zeros(pixel_xy.shape,dtype=int)
        retained=np.r_[train_indices,held_indices]
        wcs_floor[retained]=np.floor(pixel_xy[retained]).astype(int)
        train_support=footprint(train_indices,wcs_floor,radius)
        test_support=footprint(held_indices,wcs_floor,radius)
        assert not train_support&test_support
        left,right=(original[case[key]] for key in ("left","right"))
        fixed_metrics=case["fixed"]["held"]
        normalize=lambda values: np.stack([values[:,idx].mean(axis=-1)/1e17 for idx in held])
        reference=normalize(left)-normalize(right)
        for tag,test in fixed_metrics.items():
            idx=metrics.index(tag)
            assert np.isclose(np.sum(reference[:,idx]**2),test["identitySse"],rtol=1e-11,atol=0)
        if not np.isfinite(blurred[:,retained]).all():
            result.update(status="INSUFFICIENT_NATIVE_SUPPORT",invalidNativeCenters=int((~np.isfinite(blurred[:,retained]).all(axis=0)).sum()))
            results.append(result)
            continue
        a,b=(blurred,right) if case["left"]==product else (left,blurred)
        residual=normalize(a)-normalize(b)
        tests={}
        for tag,test in fixed_metrics.items():
            idx=metrics.index(tag)
            sse=float(np.sum(residual[:,idx]**2))
            base=test["identitySse"]
            tests[tag]=dict(identitySse=base,preMappingSse=sse,
                            preMappingRmsRatio=float(np.sqrt(sse/base)) if base else None,
                            postMappingRmsRatio=test["rmsRatioToIdentity"],
                            widerPostMappingRmsRatio=case["priorTrainingSelected"]["held"][tag]["rmsRatioToIdentity"])
        result.update(nativeTrainPixels=len(train_support),nativeHeldPixels=len(test_support),sharedNativePixels=0,heldMetrics=tests)
        results.append(result)
    report=dict(schema="BKL046_M8_MUSE_PRERESAMPLE_BLUR_V1",protocolSha256=PIN,product=product,comparisons=results,
                nativeKernel=capture,postMappingKernelSigmaArcsec=fixed["realizedDiscreteSigmaArcsec"],
                relativePsfMeasured=False,nativeExecutions=0,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(report,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))