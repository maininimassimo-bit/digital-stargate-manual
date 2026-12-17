"""Project archived MUSE cubes through measured Gemini slit placements."""
import hashlib
from io import BytesIO
import json
from pathlib import Path
import sys
import warnings

root,runtime,out=map(Path,sys.argv[1:])
h=root.parent
sys.path[:0]=[str(runtime),str(h/"BKL046-F656N-NGC6440-pairability-20261204/runtime-scipy")]
import numpy as np
from astropy import units as u
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import FITSFixedWarning,WCS
from scipy.ndimage import gaussian_filter,map_coordinates
from scipy.special import ndtr

warnings.filterwarnings("ignore",category=FITSFixedWarning)
epoch_root=h/"BKL046-SPCC-NGC1850-MUSE-epoche-v686"
target="4661271076597871488"
paths={
    "gemini":root/"registro-e-decomposizione-hst.json",
    "cubes":root/"muse-ritagli-fenditure.json",
    "musePositions":epoch_root/"riscontro.json",
    "musePsf":h/"BKL046-SPCC-NGC1850-MUSE-colori-epoca-v687/riscontro.json",
    "observed":root/"confronto-halfa-gmos-muse.json",
}

def sha(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file,"sha256").hexdigest()

def verified(path,digest):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=digest:
        raise ValueError(f"{path.name}: digest differs")
    return raw

v={key:json.loads(path.read_bytes()) for key,path in paths.items()}
if sha(paths["gemini"])!="33e35253816f3c54a7c3f338d8a12efbccf6a810abe8febcaa5e8d779fc68b9d":
    raise ValueError("Unexpected Gemini astrometric solution")
if sha(paths["musePositions"])!="ff505c442b5981c9362d8218764c3b2a662edfbcb20acf4e8aa56160ca4de6cc":
    raise ValueError("Unexpected MUSE astrometric solution")
if sha(paths["musePsf"])!="52d504c9a1c62c1d271004a34ae4ceecf91e4ac6084a266b7161a84883eb3e2d":
    raise ValueError("Unexpected MUSE PSF solution")
if sha(paths["observed"])!="401f9f62ab125215c449cedf474db7cf315d704ad1ae11378313ad470caf552e":
    raise ValueError("Unexpected observed comparison")

astrometry=v["gemini"]["fitDiagnostics"]
vx,vy=v["gemini"]["axisEastNorth"]
placements=v["gemini"]["profiles"]
muse_centres={e["product"]:d["cutoutCenterWorld"] for e in v["musePositions"]["products"]
              if e["registrationQualified"] for d in e["diagnostic"]["targetDiagnostic"]
              if d["sourceId"]==target and d["coveredAndMatched"]}
modes=[("bothClose",1.28,1.60,1),("bothNear",1.28,2.88,1),("bothWide",1.6,4.8,1),("bothWideQuadratic",1.6,4.8,2)]
step=.16
yy=step*np.arange(-32,33)
xx=(np.arange(32)+.5)/16-1
windows={"full":[6549.,6584.],"core":[6564.,6572.],"blue":[6549.,6564.],"red":[6572.,6584.]}

def read_cube(record):
    with fits.open(BytesIO(verified(root/record["file"],record["sha256"])),memmap=False) as ff:
        cube=np.asarray(ff["DATA"].data,dtype=float)
        var=ff["STAT"].data
        hd=ff["DATA"].header
        if list(cube.shape)!=record["shape"] or ff[0].header["SPECSYS"]!="BARYCENT" or hd["CTYPE3"]!="AWAV":
            raise ValueError("Unexpected science cube")
        wave=hd["CRVAL3"]+(np.arange(cube.shape[0])+1-hd["CRPIX3"])*hd["CD3_3"]
        wcs=WCS(hd,naxis=2)
        ok=np.isfinite(cube)&np.isfinite(var)&(var>0)
    return wave,wcs,cube,ok

def blur(cube,ok,sigma_pix):
    if sigma_pix<=0:
        return np.where(ok,cube,0),ok.astype(float)
    smooth=gaussian_filter(np.where(ok,cube,0),(0,sigma_pix,sigma_pix),mode="constant")
    support=gaussian_filter(ok.astype(float),(0,sigma_pix,sigma_pix),mode="constant")
    return smooth/np.maximum(support,1e-8),support

def aperture(wcs,origin,offset,relative_y):
    cross=xx-offset
    along=yy+relative_y
    east=along[:,None]*vx+cross[None,:]*vy
    north=along[:,None]*vy-cross[None,:]*vx
    sky=origin.spherical_offsets_by(east*u.arcsec,north*u.arcsec)
    x,y=wcs.world_to_pixel(sky)
    return [y,x]

def extract(wave,slit,fwhm,supported):
    sigma=fwhm/2.35482
    psf=ndtr((yy+.5*step)/sigma)-ndtr((yy-.5*step)/sigma)
    results={}
    hold=abs(yy)<=1.
    for name,lo,hi,degree in modes:
        rows=(abs(yy)>=lo-1e-8)&(abs(yy)<=hi+1e-8)&supported
        minimum=3 if name=="bothClose" else 4
        if np.count_nonzero(rows&(yy<0))<minimum or np.count_nonzero(rows&(yy>0))<minimum:
            results[name]={"status":"insufficient support on both sides"}
            continue
        coeff=np.polynomial.polynomial.polyfit(yy[rows],slit[:,rows].T,degree)
        background=np.polynomial.polynomial.polyval(yy[hold],coeff)
        flux=(slit[:,hold]-background)@psf[hold]/(psf[hold]@psf[hold])
        cut=((wave>=6515)&(wave<=6540))|((wave>=6593)&(wave<=6603))
        continuum=np.polyval(np.polyfit(wave[cut]-6568,flux[cut],1),wave-6568)
        stencil=(wave>=6548)&(wave<=6585)
        if not np.all(continuum[stencil]>0):
            results[name]={"status":"invalid continuum"}
            continue
        signal=1-flux/continuum
        out={}
        for label,(a,b) in windows.items():
            support=(wave>a)&(wave<b)
            coords=np.r_[a,wave[support],b]
            out[label]=float(np.trapezoid(np.interp(coords,wave,signal),coords))
        results[name]={"status":"supported","equivalentIndicesAngstrom":out,
                       "medianContinuum":float(np.median(continuum[stencil])),"projectedFlux":flux.tolist(),"backgroundRowsArcsec":yy[rows].tolist()}
    return results

outputs=[]
for record in v["cubes"]:
    wave,wcs,cube,ok=read_cube(record)
    center=SkyCoord(*muse_centres[record["product"]],unit="deg")
    scale=3600*float(np.sqrt(abs(np.linalg.det(wcs.pixel_scale_matrix))))
    muse_fwhm=v["musePsf"]["models"][record["product"]][target]["1.05/2.5/1"]["filters"]["F656N"]["fwhmArcsec"]
    records=[]
    for broadening in ("native","minus0.15","nominal","plus0.15"):
        if broadening=="native":
            dest=muse_fwhm
        else:
            dest=astrometry[0]["dxDyFwhmArcsec"][2]+{"minus0.15":-.15,"nominal":0.,"plus0.15":.15}[broadening]
        spatial_sigma=np.sqrt(max(0,dest**2-muse_fwhm**2))/2.35482
        data,support=blur(cube,ok,spatial_sigma/scale)
        for i in range(len(placements)):
            placement=placements[i]
            source=617 if i<4 else 61
            offset=0 if source==617 else -.378
            dx,_,fwhm=astrometry[3+i%2]["dxDyFwhmArcsec"]
            coords=aperture(wcs,center,placement["cross"]+dx,offset)
            coverage=np.array([map_coordinates(c,coords,order=1,mode="constant",cval=0) for c in support])
            fraction_by_row=np.min(coverage,axis=(0,2))
            supported=fraction_by_row>=.97
            min_coverage=float(np.min(fraction_by_row[abs(yy)<=1]))
            leaf={"file":placement["file"],"source":source,"offSlitControl":i<2,"seeingScenario":broadening,
                  "sigmaAddedApproxArcsec":float(spatial_sigma),"minCentralApertureSupport":min_coverage,"minSupportBySpatialRow":fraction_by_row.tolist(),"supportedBackgroundRowCount":int(np.count_nonzero(supported & (abs(yy)>1)))}
            if min_coverage<.97:
                leaf["status"]="insufficient observed support"
            else:
                projected=np.array([map_coordinates(image,coords,order=1,mode="constant",cval=0) for image in data])
                slit=np.sum(projected,axis=2)/len(xx)
                leaf["methods"]=extract(wave,slit,fwhm,supported)
                leaf["status"]="projected"
            records.append(leaf)
            print(record["epoch"],placement["file"],broadening,round(min_coverage,3),
                  {k:round(t["equivalentIndicesAngstrom"]["full"],3) for k,t in leaf.get("methods",{}).items() if t["status"]=="supported"},flush=True)
    outputs.append({"cube":record,"airWaveAngstrom":wave.tolist(),"musePsfFwhmArcsec":muse_fwhm,"projected":records})

with out.open("x",encoding="utf-8",newline="\n") as f:
    json.dump({"scope":"Forward projection of measured MUSE flux, including its measured sky structure, with approximate Gaussian PSF transfer and GMOS extraction.",
               "doesNotMatchEpochsOrNebularTimeVariation":True,
               "inputSha256":{key:sha(path) for key,path in paths.items()},
               "windowsAngstrom":windows,"spatialRowsArcsec":yy.tolist(),"results":outputs},f,indent=2,sort_keys=True)
    f.write("\n")




