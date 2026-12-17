"""Replay the M51 compensated aperture on independent Canon dark pairs."""

from collections import defaultdict
from hashlib import file_digest,sha256
from io import BytesIO
import json
import os
from pathlib import Path
import runpy
import sys
from zipfile import ZipFile


def checked(path,pin):
    raw=Path(path).read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f'Input fingerprint differs: {Path(path).name}')
    return raw


def main(runtime,kit,vc,protocol,model):
    vc_pin='0f885b509a685d2bbfa652fed26b5fb31d88fbdab0a978c641d1c7b8aa460aa9'
    checked(vc/'msvcp140.dll',vc_pin)
    plan=json.loads(checked(protocol,'a75b6f68cae31cadb94c62583d88d798bff0fc6e73cbc25e0c0fb2d4159fb63f'))
    checked(model,'b15a274f7aa64faf750ebb7009595094d2b57518c663b2b659673269f7039761')
    geometry=runpy.run_path(str(model))
    inventory=json.loads(checked(kit/'riscontro.json',plan['inputManifestSha256']))['inputs']
    archive=kit/'HeartNebula.zip'
    with archive.open('rb') as stream:
        if file_digest(stream,'sha256').hexdigest()!=plan['archiveSha256']:
            raise ValueError('Canon archive fingerprint differs')
    wheel=kit/'rawpy-wheel'
    wheel_raw=checked(kit/'rawpy-0.25.1-cp312-cp312-win_amd64.whl',
                      'fb91f8fb21b56037ecc3c062ce2de4d97fdc7d4ecb1d2738280461d74c593562')
    with ZipFile(BytesIO(wheel_raw)) as distribution:
        for item in distribution.infolist():
            if not item.is_dir() and item.filename.startswith(('rawpy/','rawpy.libs/')):
                checked(wheel/item.filename,sha256(distribution.read(item)).hexdigest())
    sys.path[:0]=[str(wheel),str(runtime)]
    with os.add_dll_directory(str(wheel/'rawpy')),os.add_dll_directory(str(vc)),ZipFile(archive) as source:
        import numpy as np
        import rawpy
        if (np.__version__,rawpy.__version__,tuple(rawpy.libraw_version))!=('2.3.5','0.25.1',(0,21,4)):
            raise ValueError('Unexpected decoding runtime')
        geometry['controls'](np)
        y,x=np.indices((27,27))-13
        r=np.hypot(x,y)
        core,ring=r<=6,(r>=9)&(r<=13)
        use=core|ring
        offsets=np.column_stack((x[use],y[use]))
        aperture=np.where(core[use],1.,-core.sum()/ring.sum())
        centers=[(x,y) for y in (14,46,78,110) for x in (14,46,78,110)]
        saved={}
        for channel,parity in [('red',0),('blue',1)]:
            for phase,coords in enumerate(plan['phaseXY']):
                locations=[geometry['interpolation'](np,np.array(center)+offsets+2*np.asarray(coords),parity,64)
                           for center in centers]
                used=[set(ids[weights>0].tolist()) for ids,weights in locations]
                if sum(map(len,used))!=len(set.union(*used)):
                    raise ValueError('Apertures overlap on native inputs')
                weights=np.zeros((len(centers),64*64))
                diag=[]
                for index,(ids,values) in enumerate(locations):
                    if ids.min()<0 or ids.max()>=64*64:
                        raise ValueError('Aperture exceeds the native tile')
                    np.add.at(weights[index],ids.ravel(),(values*aperture[:,None]).ravel())
                    diag.append(float(np.sum((values*aperture[:,None])**2)))
                if not np.allclose(weights.sum(axis=1),0,atol=1e-12):
                    raise ValueError('Aperture does not remove a constant background')
                saved[channel,phase]=(weights,np.sum(weights**2,axis=1),np.asarray(diag),used)

        detail=[]
        for group,exposure,count in [('biases',1,5),('darks',60,8)]:
            selected=sorted((r for r in inventory[group] if
                             (r['iso'],r['secondsNumerator'],r['secondsDenominator'])==(800,exposure,1)),
                            key=lambda r:r['dateTimeOriginal'])
            if len(selected)//2!=count:
                raise ValueError('Canon exposure roster differs')
            frames=[]
            for record in selected[:2*count]:
                raw=source.read(record['member'])
                if sha256(raw).hexdigest()!=record['sha256']:
                    raise ValueError('Canon exposure fingerprint differs')
                with rawpy.imread(BytesIO(raw)) as image:
                    pattern=bytes(image.color_desc[i] for i in image.raw_colors_visible[:2,:2].ravel())
                    view=image.raw_image_visible
                    if pattern!=b'RGGB' or view.shape!=(2602,3908):
                        raise ValueError('Unexpected Bayer geometry')
                    frames.append([view[y:y+128,x:x+128].copy() for y,x in plan['tilesTopLeftYX']])
            for tile in range(len(plan['tilesTopLeftYX'])):
                samples=np.asarray([frame[tile] for frame in frames],dtype=float)
                for channel,parity in [('red',0),('blue',1)]:
                    raw=samples[:,parity::2,parity::2].reshape(2*count,-1)
                    differences=(raw[1::2]-raw[::2])/np.sqrt(2)
                    for pair in range(count):
                        train=np.arange(count)!=pair
                        typical=np.median(raw[np.repeat(train,2)],axis=0)
                        center=np.median(typical)
                        threshold=max(plan['hotPixelFloorDN'],plan['hotPixelScaledMadFactor']*1.4826*np.median(abs(typical-center)))
                        pixel_ok=abs(typical-center)<=threshold
                        for phase,coords in enumerate(plan['phaseXY']):
                            weights,shared,diag,used=saved[channel,phase]
                            good=np.array([pixel_ok[sorted(ids)].all() for ids in used])
                            if good.sum()<8:
                                detail.append({'series':group,'pair':pair,'tile':tile,'channel':channel,'phase':phase,'used':int(good.sum()),'measured':False})
                                continue
                            ids=sorted(set.union(*(item for item,ok in zip(used,good,strict=True) if ok)))
                            variance=np.var(differences[train][:,ids],axis=1,ddof=1).mean()
                            flux=weights[good]@differences[pair]
                            pred=np.sqrt(variance*np.column_stack((shared[good],diag[good])))
                            z=flux[:,None]/pred
                            detail.append({'series':group,'pair':pair,'tile':tile,'channel':channel,'phase':phase,
                                           'used':int(good.sum()),'measured':True,'normalizedFluxes':z.tolist(),
                                           'sharedToDiagonalStd':float(np.median(pred[:,0]/pred[:,1]))})
    summary=[]
    grouped=defaultdict(list)
    for row in detail:
        grouped[row['series'],row['channel'],row['phase']].append(row)
    for (series,channel,phase),rows in sorted(grouped.items()):
        good=[row for row in rows if row['measured']]
        z=np.concatenate([row['normalizedFluxes'] for row in good])
        pair_stats=[]
        for pair in sorted({row['pair'] for row in good}):
            packs=np.concatenate([row['normalizedFluxes'] for row in good if row['pair']==pair])
            center=np.median(packs,axis=0)
            pair_stats.append((1.4826*np.median(abs(packs-center),axis=0)).tolist())
        summary.append({'series':series,'channel':channel,'phase':phase,'numberOfApertures':len(z),
                        'medianStdFactorSharedToDiagonal':float(np.median([row['sharedToDiagonalStd'] for row in good])),
                        'medianPairRobustStdSharedThenDiagonal':np.median(pair_stats,axis=0).tolist(),
                        'pairRobustStdSharedThenDiagonal':pair_stats,'rejectedTilePairCombinations':len(rows)-len(good)})
    return {'apertureNativePixels':[6,9,13],'phaseCfaSamplePixels':plan['phaseXY'],
            'disjointSupportsWithinTileAndPhase':True,'maskAndNoiseExcludeWholeTestPair':True,
            'sameM51ApertureGeometry':True,'sameM51RegistrationTransforms':False,
            'measurementsUseDarkDifferences':True,'visualCppRuntimeSha256':vc_pin,
            'summary':summary,'nativeExecutions':0,'scientificClosure':False}


if __name__=='__main__':
    print(json.dumps(main(*map(Path,sys.argv[1:])),sort_keys=True,allow_nan=False))
