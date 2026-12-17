"""Screen wide-field registration of the two GO9018 FLTs against GO9433 A8."""

from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


ROOT = Path(__file__).resolve().parent
PLAN = "fa8388a680bd22c400d0aa3092e5eb23b6cb71f9602f1ddf5d1597aab1545d52"
SOURCE_PLAN = "7356dbc25117f005b491cc5e02b25a2debb4ee7aff34e7c8a456b9d8a1c5d34e"
ASTRO = "763d3f0ed03332598d864f63ad3caf28a154f77652a0c16ce39b995368d516ad"
REG = "85267f3b793ac67c35330e8ff115cd30f94c4e4edd83692c985179ccd5560306"
PINS = "7739adb52b50e127a05b040dd2caa40b2cf784a00ae664e9e0b5d2bb19690b02"


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Bad pin for {path.name}")
    return raw


def prepared(image, valid, taper):
    median = np.median(image[valid])
    centered = np.where(valid,image-median,0)
    scale = max(1,float(np.quantile(np.abs(centered[valid]),.90)))
    compressed = np.arcsinh(centered/scale)
    return (compressed-gaussian_filter(compressed,4))*valid*taper


def sources_only(image, valid, taper):
    median = np.median(image[valid])
    sigma = max(1,float(1.4826*np.median(np.abs(image[valid]-median))))
    excess = np.where(valid,np.maximum(image-median-4*sigma,0),0)
    compressed = np.arcsinh(excess/sigma)
    return (compressed-gaussian_filter(compressed,4))*valid*taper


def offset(source,target,valid):
    width = source.shape[0]
    win = np.hanning(width)
    a,b = (prepared(image,valid,np.outer(win,win)) for image in (source,target))
    norm = np.linalg.norm(a)*np.linalg.norm(b)
    if norm <= 0:
        return {"status":"flat-image"}
    corr = fftconvolve(b,a[::-1,::-1],mode="full")/norm
    c = width-1
    radius = 96
    search = corr[c-radius:c+radius+1,c-radius:c+radius+1]
    y,x = np.unravel_index(np.argmax(search),search.shape)
    peak = float(search[y,x])
    gy,gx = np.ogrid[:search.shape[0],:search.shape[1]]
    second = float(search[(gy-y)**2+(gx-x)**2>16].max())
    diagnostic = {"coefficient":peak,"competingCoefficient":second,
                  "integerXY":[int(x-radius),int(y-radius)]}
    if x in (0,2*radius) or y in (0,2*radius):
        return {**diagnostic,"status":"correlation-boundary"}
    if peak < .15 or peak < 1.2*second:
        return {**diagnostic,"status":"weak-or-ambiguous"}

    def parabola(left,right):
        curvature = left-2*peak+right
        return float(.5*(left-right)/curvature) if curvature < 0 else 0

    return {**diagnostic,"status":"matched",
            "shiftXY":[x-radius+parabola(search[y,x-1],search[y,x+1]),
                       y-radius+parabola(search[y-1,x],search[y+1,x])]}


def control_tile(ref, target_frames, center):
    rd,rq,_,rw,_ = ref
    x,y = np.rint(center).astype(int)
    dx,dy = np.meshgrid(np.arange(-128,128),np.arange(-128,128))
    x,y = dx+x,dy+y
    ny,nx = rd.shape
    if x.min()<0 or y.min()<0 or x.max()>=nx or y.max()>=ny:
        return {"status":"reference-edge"}
    ref_data = rd[y,x]
    world = rw.all_pix2world(np.column_stack((x.ravel(),y.ravel())),0)
    target_choices=[]
    for frame in target_frames.values():
        td,tq,_,tw,chip = frame
        projected = tw.all_world2pix(world,0,quiet=True,maxiter=30,tolerance=1e-5).T.reshape(2,*x.shape)
        px,py = projected
        ty,tx = td.shape
        inside = np.isfinite(px)&np.isfinite(py)&(px>=1)&(py>=1)&(px<tx-2)&(py<ty-2)
        if inside.mean()<.8:
            continue
        ix,iy = np.where(inside,px,0).astype(int),np.where(inside,py,0).astype(int)
        valid = inside & (rq[y,x]==0) & np.isfinite(ref_data)
        for ddy in (0,1):
            for ddx in (0,1):
                valid &= (tq[iy+ddy,ix+ddx]==0) & np.isfinite(td[iy+ddy,ix+ddx])
        if valid.mean() < .8:
            continue
        sample = map_coordinates(td,[np.where(valid,py,0),np.where(valid,px,0)],order=1,prefilter=False)
        target_choices.append({"chip":chip,"validFraction":float(valid.mean()),**offset(ref_data,sample,valid)})
    if len(target_choices)!=1:
        return {"status":"candidate-coverage","choices":target_choices}
    return target_choices[0]


def region_fit(region,ref,target_frames):
    center = np.array(region["registeredCenterXY"])
    tiles = []
    for j in range(3):
        for i in range(3):
            xy = center+300*(np.array([i,j])-1)
            tiles.append({"gridXY":[i,j],"heldOut":bool((i+j)%2),**control_tile(ref,target_frames,xy)})
    train,test = (np.array([r["shiftXY"] for r in tiles if r["status"]=="matched" and r["heldOut"]==flag])
                  for flag in (False,True))
    row = {"ordinal":region["ordinal"],"tiles":tiles,"training":len(train),"heldOut":len(test),"qualified":False}
    if len(train)<3 or len(test)<2:
        return row
    shift = np.median(train,axis=0)
    p90 = float(np.quantile(np.linalg.norm(test-shift,axis=1),.90))
    row.update(shiftInA8Pixels=shift.tolist(),heldOutP90Pixels=p90)
    if p90>1:
        return row
    world = ref[3].all_pix2world((center+shift)[None,:],0)
    cores = []
    for _,dq,_,wcs,chip in target_frames.values():
        xy = wcs.all_world2pix(world,0,quiet=True)[0]
        x,y = np.rint(xy).astype(int)
        if 3<=x<dq.shape[1]-3 and 3<=y<dq.shape[0]-3:
            patch = dq[y-3:y+4,x-3:x+4]
            cores.append({"chip":chip,"centerXY":xy.tolist(),"centralDQ":int(dq[y,x]),
                          "pixelCountDQ256":int(np.count_nonzero(patch&256)),
                          "nonzeroDQ":int(np.count_nonzero(patch))})
    row.update(qualified=len(cores)==1,centers=cores)
    return row


if __name__=="__main__":
    source_mode = sys.argv[1:2]==["--sources"]
    if source_mode:
        sys.argv.pop(1)
        prepared = sources_only
    raw_dir,a8_path,runtime,scipy,output = map(Path,sys.argv[1:])
    sys.path[:0] = [str(runtime),str(scipy)]
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import WCS
    from scipy.ndimage import gaussian_filter,map_coordinates
    from scipy.signal import fftconvolve

    plan = SOURCE_PLAN if source_mode else PLAN
    checked(ROOT / ("PROTOCOLLO-SORGENTI.md" if source_mode else "PROTOCOLLO.md"),plan)
    upstream = ROOT.parent / "BKL046-GO9433-A8-Registrazione-20261210"
    checked(upstream / "registra.py",ASTRO)
    regions = json.loads(checked(upstream / "riscontro-0.json",REG))["rows"]
    pins = json.loads(checked(ROOT.parent / "BKL046-GO9433-Pose-Brevi-Indipendenti-20261210/impronte.json",PINS))
    astro = runpy.run_path(str(upstream / "registra.py"))
    load = astro["image"]
    load.__globals__.update(np=np,fits=fits,WCS=WCS)
    a8 = load(a8_path,astro["A8"],1.0,"j6mfa8v8q")
    results=[]
    for exposure in ("j8c002o6q","j8c012pnq"):
        leaf = exposure+"_flt.fits"
        target = load(raw_dir / leaf,pins[leaf],5.0,exposure)
        rows = [region_fit(row,a8[row["a8Extension"]],target) for row in regions]
        results.append({"exposure":exposure,"sha256":pins[leaf],"rows":rows})
        for row in rows:
            print(exposure,row["ordinal"],row["training"],row["heldOut"],row.get("shiftInA8Pixels"),
                  row.get("heldOutP90Pixels"),row.get("centers"))
    report={"schema":"BKL046_GO9433_FIVE_SECOND_WIDE_REGISTRATION_V1","protocolSha256":plan,
            "a8Sha256":astro["A8"],"registrationSha256":REG,"exposures":results,
            "photometryVerified":False,"nativeExecutions":0,"scientificClosures":0}
    with output.open("x",encoding="utf-8",newline="\n") as file:
        json.dump(report,file,indent=2,sort_keys=True,allow_nan=False)
        file.write("\n")
