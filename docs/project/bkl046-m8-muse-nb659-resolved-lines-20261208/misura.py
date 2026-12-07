"""Measure resolved M8 line mixtures and propagate them through NB_659 responses."""
from hashlib import file_digest,sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

ROOT=Path("O:/")
PINS={
    "BKL046-M20-NB659-Segmento-C-20261207/segmenti.json":"893d5e55c3f32eee9e3c496f2adc720ac869db6c3fcdce87a78eec810d82eb65",
    "BKL046-M20-VPHAS-Risposta-Halpha-20261207/r_SDSS.xml":"90d955118eca352468cf463ed7f215535c343af7c62db1f0c2a2528c630630e6",
    "BKL046-M8-Pesi-Pixel-20261207/ingressi.json":"33fe0c6306ddfc94faf564d6f8db33697b8a75ea3a8580b5f9d9bc6194073389",
}
CUBES=(
    ("ADP.2023-09-01T12:56:41.557","7fc6a86337247d3c0c920ad0c1e56019a5899576bb16d6dc36805d1115a8b036","22deb1f4fd17259ebced2c5e888138ed128f0142dc0fa879097cb3a837baa924"),
    ("ADP.2023-08-30T11:07:04.738","fa195ee57fb282d007ae054932fc8eb8d65adcffdf845b89cc3892df490e7eb5","b7167b3d82a1cc933306d842129fa57dad130c7bb116924ba9ef9beeb82179bf"),
    ("ADP.2023-08-31T15:47:56.161","102d52ca617683b32e5956b76083dcb063c4566208346649d3f46691d30c1d3d","2daea763f510131b0b6134f746743f0c85d64040b1098b81dd61a103cd2564f2"),
)
SODA="https://dataportal.eso.org/dataPortal/soda/sync"
LINES=(6548.05,6562.80,6583.45)
SHIFTS=(-6.5,0.,10.7)
ALPHAS=(-2.,0.,2.)
BOX=20
sys.path.insert(0,str(ROOT/"BKL046-ACS-WFC-runtime-7.2.0"))
import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS


def need(condition,reason):
    if not condition:
        raise ValueError(reason)


def pinned(path,digest):
    raw=Path(path).read_bytes()
    need(sha256(raw).hexdigest()==digest,"PIN:"+path.name)
    return raw


def summary(samples):
    return [float(v) for v in np.percentile(samples,[5,50,95])]


def response_grid():
    leaf="BKL046-M20-NB659-Segmento-C-20261207/segmenti.json"
    digitized=json.loads(pinned(ROOT/leaf,PINS[leaf]))
    bx,by=np.asarray(digitized["curves"]["B"]["points"],dtype=float).T
    need(np.all(np.diff(bx)>0) and abs(np.trapezoid(by,bx)-103.38)<.03,"SEGMENT_B_TABLE")
    leaf="BKL046-M20-VPHAS-Risposta-Halpha-20261207/r_SDSS.xml"
    table=ET.fromstring(pinned(ROOT/leaf,PINS[leaf])).find(".//{*}TABLE")
    meta={x.attrib["name"]:x.attrib["value"] for x in table.findall("{*}PARAM")}
    need(meta["filterID"]=="Paranal/OmegaCAM.r_SDSS","R_FILTER")
    rx,ry=np.array([[float(v.text) for v in row] for row in table.findall(".//{*}TABLEDATA/{*}TR")]).T

    def continuum(w,t,alpha):
        grid=np.union1d(w,np.arange(w.min(),w.max(),.20))
        return float(np.trapezoid(np.interp(grid,w,t)*grid*(grid/LINES[1])**alpha,grid))

    rints={a:continuum(rx,ry,a) for a in ALPHAS}
    scenarios=[]
    for shift in SHIFTS:
        x=bx+shift
        for alpha in ALPHAS:
            norm=continuum(x,by,alpha)/rints[alpha]
            scenarios.append((shift,alpha,norm,x,by))
    return (rx,ry),scenarios


def exposure_layout(vphas_dir):
    leaf="BKL046-M8-Pesi-Pixel-20261207/ingressi.json"
    entry=json.loads(pinned(ROOT/leaf,PINS[leaf]))["ha-sci.fz"]
    path=vphas_dir/"ha-sci.fz"
    with path.open("rb") as stream:
        need(path.stat().st_size==entry["bytes"] and file_digest(stream,"sha256").hexdigest()==entry["sha256"],
             "VPHAS_BYTES")
    maps={}
    with fits.open(path) as hdul:
        h=hdul[0].header
        need(h["FILTER"]=="NB_659" and h["HIERARCH ESO INS FILT1 ID"]=="PS30"
             and h["HIERARCH ESO INS FILT1 NO"]==11 and len(hdul)==33,"NB659_LAYOUT")
        for ext in range(1,len(hdul)):
            maps[ext]=(hdul[ext].name, WCS(hdul[ext].header).celestial,hdul[ext].shape)
    return maps


def folded(observed, wavelength, by_line, step, red, scenarios):
    rx,ry=red
    line=by_line[0]|by_line[1]|by_line[2]
    strength=observed[line]*step
    wave=wavelength[line]
    rprofile=np.interp(wave,rx,ry,left=0,right=0)*wave
    results=[]
    for shift,alpha,norm,x,y in scenarios:
        nbprofile=np.interp(wave,x,y,left=0,right=0)*wave
        nb=float(strength@nbprofile)
        r=float(strength@rprofile)
        if nb<=0 or r<=0:
            return None
        halpha_only=by_line[1][line]
        nbha=float(strength[halpha_only]@nbprofile[halpha_only])
        rha=float(strength[halpha_only]@rprofile[halpha_only])
        if nbha<=0 or rha<=0:
            return None
        results.append((norm*r/nb, norm*rha/nbha, 1-nbha/nb))
    return np.array(results)


def measure(path, entry, vphas, red, scenarios):
    identity,digest,_=entry
    with path.open("rb") as stream:
        need(file_digest(stream,"sha256").hexdigest()==digest,"CUBE_BYTES")
    with fits.open(path,memmap=True) as hdul:
        hdul.verify("exception")
        data,var=hdul["DATA"],hdul["STAT"]
        h=data.header
        need(hdul[0].header["ARCFILE"]==identity+".fits" and hdul[0].header["INSTRUME"]=="MUSE"
             and h["CTYPE3"]=="AWAV" and h["CUNIT3"].lower()=="angstrom"
             and data.shape==var.shape and h["BUNIT"]=="10**(-20)erg.s**(-1).cm**(-2).angstrom**(-1)",
             "FITS_IDENTITY")
        n,rows,cols=data.shape
        step=float(h["CD3_3"])
        wavelength=float(h["CRVAL3"])+(np.arange(1,n+1)-float(h["CRPIX3"]))*step
        need(step==1.25 and wavelength.min()<=6501.25 and wavelength.max()>=6648.75,"AIR_WAVELENGTH_SUPPORT")
        sky=WCS(h).celestial
        windows=np.array([np.abs(wavelength-center)<=4.5 for center in LINES])
        background=((wavelength>=6506)&(wavelength<=6528))|((wavelength>=6602)&(wavelength<=6625))
        need(np.all(windows.sum(axis=1)>=7) and not (windows&background).any(),"SEPARATE_WINDOWS")
        basis=np.column_stack((np.ones(n),(wavelength-LINES[1])/50.))
        inv=np.linalg.pinv(basis[background])
        weights=windows.astype(float)*step
        influence=weights.copy()
        influence[:,background]-=weights@basis@inv
        y=np.arange(rows//BOX)*BOX
        x=np.arange(cols//BOX)*BOX
        half=(BOX-1)/2
        xx,yy=np.meshgrid(x+half,y+half)
        positions=sky.pixel_to_world(xx.ravel(),yy.ravel())
        detector=[[] for _ in positions]
        for ext,(name,projection,(height,width)) in vphas.items():
            px,py=projection.world_to_pixel(positions)
            for k in np.flatnonzero(np.isfinite(px)&np.isfinite(py)&(px>=0)&(py>=0)&(px<width)&(py<height)):
                detector[k].append((ext,name))
        bins=[]
        exposures=[]
        rejected={}
        for index,(cy,cx) in enumerate(zip(yy.flat,xx.flat,strict=True)):
            j=int(cy-half)
            i=int(cx-half)
            patch=np.asarray(data.data[:,j:j+BOX,i:i+BOX],dtype=np.float64)
            variance=np.asarray(var.data[:,j:j+BOX,i:i+BOX],dtype=np.float64)
            good=np.all(np.isfinite(patch)&np.isfinite(variance)&(variance>0),axis=0)
            used=int(good.sum())
            if used<.7*BOX*BOX:
                rejected["coverage"]=rejected.get("coverage",0)+1
                continue
            if len(detector[index])!=1 or not 17<=detector[index][0][0]<=24:
                rejected["no_unique_segment_B"]=rejected.get("no_unique_segment_B",0)+1
                continue
            f=patch[:,good].sum(axis=1)/used
            v=variance[:,good].sum(axis=1)/(used*used)
            continuum=basis@(inv@f[background])
            resid=f-continuum
            line=influence@f
            sigma=np.sqrt((influence*influence)@v)
            snr=line/sigma
            if not (snr[1]>=20 and snr[2]>=10 and snr[0]>=5):
                rejected["diagonal_snr"]=rejected.get("diagonal_snr",0)+1
                continue
            outcome=folded(resid,wavelength,windows,step,red,scenarios)
            if outcome is None:
                rejected["response"]=rejected.get("response",0)+1
                continue
            nominal=outcome[4]
            ext,name=detector[index][0]
            pos=positions[index]
            bins.append(dict(x=i,y=j,spaxels=used,ra=float(pos.ra.deg),dec=float(pos.dec.deg),
                            vphasExtension=ext,vphasDetector=name,lineFlux=line.tolist(),
                            diagonalSnr=snr.tolist(),nii6583PerHalpha=float(line[2]/line[1]),
                            niiDoubletRatio=float(line[2]/line[0]),nominal=nominal.tolist(),
                            sameAlphaRangeAcrossSegmentBShift=[float(outcome[1::3,0].min()),float(outcome[1::3,0].max())]))
            exposures.append(outcome)
    need(bool(bins),"NO_RESOLVED_SEGMENT_B")
    a=np.stack(exposures)
    return dict(cube=identity,cutoutSha256=digest,acceptedBins=len(bins),rejections=rejected,bins=bins,
                nii6583PerHalphaP05P50P95=summary([b["nii6583PerHalpha"] for b in bins]),
                niiDoubletRatioP05P50P95=summary([b["niiDoubletRatio"] for b in bins]),
                continuumMatchedLineRemovedP05P50P95=summary(a[:,4,0]),
                halphaOnlyLineRemovedP05P50P95=summary(a[:,4,1]),
                observedNiiContributionNbP05P50P95=summary(a[:,4,2]),
                relativeChangeVsHalphaOnlyP05P50P95=summary(a[:,4,0]/a[:,4,1]-1),
                acrossAllShiftsSlopesAndBins=[float(a[:,:,0].min()),float(a[:,:,0].max())])


def main(cubes_dir,vphas_dir,output):
    red,scenarios=response_grid()
    vphas=exposure_layout(vphas_dir)
    cubes=[]
    for i,entry in enumerate(CUBES,1):
        identity,_,digest=entry
        here=Path(__file__).parent
        link=pinned(here/f"datalink-{i}.xml",digest)
        need(identity.encode() in link and SODA.encode() in link,"DATALINK_BINDING")
        label=f"MUSE-{i}-6500-6650.fits"
        cubes.append(measure(cubes_dir/label,entry,vphas,red,scenarios))
    report=dict(schema="BKL046_M8_MUSE_RESOLVED_NB659_B_LINE_RESPONSE_V1",pins=PINS,
                sodaEndpoint=SODA,sodaBandMeters=[6.5e-7,6.65e-7],spaxelsEachBinSide=BOX,
                minimumValidSpaxelFraction=.70, segment="B", 
                restAirLinesAngstrom=LINES, modelSegmentBShiftAngstrom=SHIFTS,broadbandContinuumSlopesF_lambda=ALPHAS,
                nominalBinVectorOrder=["continuumMatchedFractionRemoved","HalphaOnlyFractionRemoved","NiiContributionToNb"],
                hypothesisBothBandsPhotonWeight=True, localMeasuredExposureThroughput=False,
                cubeMarginalErrorsIncludeCovariance=False, expectedIndependentPointings=False,
                absoluteDiffuseCalibration=False, nativeExecutions=0, scientificClosures=0,cubes=cubes)
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
