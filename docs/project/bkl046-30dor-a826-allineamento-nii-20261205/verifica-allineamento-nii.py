"""Fit differential spatial response on nitrogen lines before comparing H-alpha."""
from hashlib import file_digest
import json
from pathlib import Path
import runpy
import sys
import tempfile

root,work,runtime,scipy,output=map(Path,sys.argv[1:])


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


reference=root/"BKL046-30Dor-A826-NII-controllo-20261205"
source=reference/"verifica-controllo-nii.py"
if digest(source)!="2e0e263e6fa88b49505ee9788c5c7d8fd3ee506507c0f38f41e49ed7c9d6cd9e":
    raise ValueError("Frozen nitrogen reference code differs")
with tempfile.TemporaryDirectory(prefix="A826-align-",dir=work) as temporary:
    temp=Path(temporary)/"reference.json"
    old=sys.argv
    try:
        sys.argv=[str(source),str(root),str(reference),str(runtime),str(scipy),str(temp)]
        evidence=runpy.run_path(str(source))
    finally:
        sys.argv=old
    if digest(temp)!="c3771a27ca556ec03662a2ec131d2d6e2c8fb11eb0ae840a272cee47a0b1c40e":
        raise ValueError("Frozen nitrogen report could not be replicated")

np=evidence["np"]
from scipy.ndimage import gaussian_filter

components=("NII6548","NII6583")
modes=("nearest","bilinear")
SIGMAS=(0.,.5,1.,1.5,2.,2.5,3.)
SHIFTS=(-2,-1,0,1,2)
MIN_WEIGHT=.8
TARGET="target25"
INNER="annulus1.5-6arcsec"
OUTER="annulus6-10arcsec"
regions=evidence["regions"]


def line_map(wave,data,centre):
    dist=wave-centre
    core=abs(dist)<=3.125
    blue=(dist>=-7.5)&(dist<=-4.0)
    red=(dist>=4.0)&(dist<=7.5)
    if core.sum()<4 or blue.sum()<2 or red.sum()<2:
        raise ValueError("Nitrogen sideband lacks support")
    b,r=data[blue].mean(axis=0),data[red].mean(axis=0)
    slope=(r-b)/(wave[red].mean()-wave[blue].mean())
    continuum=b+(wave[core]-wave[blue].mean())[:,None,None]*slope
    return (data[core]-continuum).sum(axis=0)*1.25


def properties(a,b,mask):
    return float(np.sqrt(np.mean((a[mask]-b[mask])**2)))


def affine(low,high,mask):
    observed=np.concatenate([low[i][mask] for i in range(2)])
    target=np.concatenate([high[i][mask] for i in range(2)])
    n=int(mask.sum())
    column=np.column_stack((observed,np.repeat([1.,0.],n),np.repeat([0.,1.],n)))
    params,_,rank,_=np.linalg.lstsq(column,target,rcond=None)
    if rank!=3 or not .1<=params[0]<=3.:
        return None
    scale=float(params[0])
    residual=column@params-target
    return scale,params[1:],float(np.sqrt(np.mean(residual**2)))


def best_case(items,first,second,train,weighted_maps):
    # Only training pixels in [N II] enter this search.
    baseline=affine(items[first][0],items[second][0],train)
    if baseline is None:
        raise ValueError("No unshifted baseline fit on nitrogen")
    best=(np.inf,None)
    for moved,reference in ((first,second),(second,first)):
        fixed=items[reference][0]
        for sigma in SIGMAS:
            blur=weighted_maps[moved][sigma]
            for dx in SHIFTS:
                for dy in SHIFTS:
                    warped=np.roll(blur,(dy,dx),axis=(1,2))
                    result=affine(warped,fixed,train)
                    if result is None:
                        continue
                    scale,bias,rms=result
                    if rms<best[0]:
                        best=(rms,(moved,reference,sigma,dx,dy,scale,bias,warped,fixed))
    return best[1]



output_rows={}
for mode in modes:
    available=evidence["fits_data"]
    common=np.logical_and.reduce([row[1][mode][1].all(axis=0) for row in available.values()])
    source_weight=common.astype(float)
    weights={sigma:gaussian_filter(source_weight,sigma,truncate=3.0) if sigma else source_weight
             for sigma in SIGMAS}
    # Every candidate is evaluated on the same pixels. The Gaussian support
    # floor allows masked neighbours without treating their flux as zero.
    support=common.copy()
    for weight in weights.values():
        for dx in SHIFTS:
            for dy in SHIFTS:
                support &= np.roll(weight>=MIN_WEIGHT,(dy,dx),axis=(0,1))
    support[:11,:]=support[-11:,:]=False
    support[:,:11]=support[:,-11:]=False
    grid={name:region&support for name,region in regions.items()}
    if min(int(grid[INNER].sum()),int(grid[OUTER].sum()))<50:
        raise ValueError(f"{mode}: insufficient common annulus support {[(name,int(mask.sum())) for name,mask in grid.items()]}")
    raw={}
    for label,(wave,modeset) in available.items():
        data=modeset[mode][0]
        fitted=evidence["results"][mode][TARGET]["cubes"][label]["joint"]
        maps=np.stack([line_map(wave,data,fitted["lines"][line]["centreA"]) for line in components])
        # Normalize the nitrogen objective by each line's characteristic amplitude, common to all cubes.
        measures=np.array([np.quantile(abs(layer[grid[INNER]|grid[OUTER]]),.75) for layer in maps])
        ix=int(np.argmin(abs(wave-6568.73876953125)))
        contrast=data[ix]-.5*(data[ix-2]+data[ix+2])
        raw[label]=(maps,contrast,measures)
    reference_norm=np.stack([entry[2] for entry in raw.values()]).mean(axis=0)
    items={label:(entry[0]/reference_norm[:,None,None],entry[1]) for label,entry in raw.items()}
    def convolve(layer,sigma):
        filled=np.where(common,layer,0.)
        blurred=gaussian_filter(filled,sigma,truncate=3.0) if sigma else filled
        return np.divide(blurred,weights[sigma],out=np.full_like(blurred,np.nan),where=weights[sigma]>=MIN_WEIGHT)
    weighted_maps={label:{sigma:np.stack([convolve(row,sigma) for row in maps])
                          for sigma in SIGMAS} for label,(maps,_) in items.items()}
    for pair in (("A826","A785"),("A826","A818"),("A785","A818")):
        first,second=pair
        for trained,held in ((INNER,OUTER),(OUTER,INNER)):
            candidate=best_case(items,first,second,grid[trained],weighted_maps)
            if candidate is None:
                raise ValueError("No suitable nitrogen alignment")
            moved,ref,sigma,dx,dy,scale,bias,warped,fixed=candidate
            matched=scale*warped+bias[:,None,None]
            h_match=np.roll(convolve(items[moved][1],sigma),(dy,dx),axis=(0,1))
            source_ok=np.roll(weights[sigma]>=MIN_WEIGHT,(dy,dx),axis=(0,1))
            source_ok[:11,:]=source_ok[-11:,:]=False
            source_ok[:,:11]=source_ok[:,-11:]=False
            candidate_grid={**grid,TARGET:regions[TARGET]&common&source_ok}
            nitrogen_at_target=grid[TARGET]
            sign=1 if moved==first else -1
            adjusted_h=sign*(h_match-items[ref][1]/scale) if moved==first else items[ref][1]-scale*h_match
            # The fixed orientation for the unwarped check matches the chosen transformed pair.
            baseline=affine(items[moved][0],items[ref][0],grid[trained])
            baseline_scale,baseline_bias,_=baseline
            baseline_maps=baseline_scale*items[moved][0]+baseline_bias[:,None,None]
            plain_h=items[moved][1]-items[ref][1]/baseline_scale if moved==first else (
                items[ref][1]-baseline_scale*items[moved][1])
            rows={}
            for name,area in candidate_grid.items():
                nitrogen_area=nitrogen_at_target if name==TARGET else area
                nitrogen_mask=nitrogen_area[None,...].repeat(2,axis=0)
                def median_contrast(field):
                    return float(np.median(field[area])) if area.any() else None
                rows[name]={"commonSpaxels":int(area.sum()),
                            "niiStrictSpaxels":int(nitrogen_area.sum()),
                            "niiRmsBaseline":properties(baseline_maps,items[ref][0],nitrogen_mask) if nitrogen_area.any() else None,
                            "niiRmsWarped":properties(matched,fixed,nitrogen_mask) if nitrogen_area.any() else None,
                            "hAlphaUnscaledContrast":median_contrast(items[first][1]-items[second][1]),
                            "hAlphaUnwarpedScaledContrast":median_contrast(plain_h),
                            "hAlphaWarpedScaledContrast":median_contrast(adjusted_h)}
            output_rows[f"{mode}/{first}-{second}/{trained}"]={
                "training":trained,"held":held,"warpedCube":moved,"referenceCube":ref,
                "blurSigmaPixels":sigma,"offsetPixels":[dx,dy],"nitrogenScale":scale,"apertures":rows}
report={"scope":"descriptive nitrogen-guided spatial alignment on common weighted celestial support",
        "model":"translation plus one-sided Gaussian blur, common scale and independent nitrogen offsets",
        "minimumGaussianSupport":MIN_WEIGHT,"hAlphaTrained":False,"fits":output_rows,"scientificEquivalenceVerified":False}
with output.open("x",encoding="utf-8",newline="\n") as out:
    json.dump(report,out,sort_keys=True,indent=2)
    out.write("\n")
print(json.dumps({"fits":len(output_rows)}))