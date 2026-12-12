import itertools
import json
from hashlib import file_digest,sha256
from pathlib import Path
import sys
import xml.etree.ElementTree as ET


def check(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Different source {path.name}")
    return raw


def main():
    directory,runtime,support,archive=map(Path,sys.argv[1:])
    loader=archive/"BKL046-N11-DeMCELS-sensibilita-PSF-20261203"/"verifica.py"
    source=check(loader,"20385a0513c0246d25161b143a8609ee3c629cf339804cde3926fdcca1b03458")
    front,found,_=source.decode().partition("    observations = []")
    if not found:
        raise ValueError("Frozen DeMCELS data boundary absent")
    ns={"__file__":str(loader)}
    args=sys.argv
    try:
        sys.argv=[str(loader),str(directory),str(runtime),str(support),str(archive)]
        exec(compile(front+"    return locals()\n",str(loader),"exec"),ns)
        loaded=ns["main"]()
    finally:
        sys.argv=args

    np,fits,WCS=(loaded[k] for k in ("np","fits","WCS"))
    sky,clear=loaded["grids"]["N11B"]
    radius,ring=(loaded[k] for k in ("radius","ring"))
    image_root=archive/"BKL046-N11B-HST-copertura-continuo-20261203"
    cutouts=json.loads(check(image_root/"ritagli.json","11da0b95904ab8157920d4a87afb9749bcb9fe051aaa031dae583a88ec1494b2"))
    curves=json.loads(check(image_root/"passabande.json","b9606c2680b427bbecd127d4264c744d11e8811870248600d2c45b584ad46580"))
    filters=("F550M","F658N","F660N","F814W")
    if len(cutouts)!=16 or len(curves)!=4:
        raise ValueError("Unexpected archive inventory")
    cutmap={(r["dataset"],r["extension"]):r for r in cutouts}
    curvemap={}
    for item in curves:
        band=Path(item["name"]).stem
        doc=ET.fromstring(check(image_root/item["name"],item["sha256"]))
        meta={r.attrib.get("name"):r.attrib.get("value") for r in doc.findall(".//{*}PARAM")}
        if meta["filterID"]!="HST/ACS_WFC."+band or meta["WavelengthUnit"]!="Angstrom":
            raise ValueError("Unexpected bandpass definition")
        xy=np.array([[float(val.text) for val in r] for r in doc.findall(".//{*}TR")])
        wave,t=np.transpose(xy[np.argsort(xy[:,0])])
        if np.any(np.diff(wave)<=0) or not np.isfinite(t).all() or np.any(t<0):
            raise ValueError("Malformed ACS bandpass")
        integrand=t*wave
        norm=np.trapezoid(integrand,wave)
        slope=np.trapezoid((wave-6564.61)/1000*integrand,wave)/norm
        curvemap[band]=(wave,integrand,norm,slope)

    from astropy import units as u
    from astropy.coordinates import SkyCoord
    from astropy.wcs.utils import proj_plane_pixel_scales
    from scipy.ndimage import gaussian_filter,map_coordinates

    source=archive/"BKL046-N11B-spettroscopia-riferimento-20261203"
    spectro=json.loads(check(source/"riscontro.json","d669e9e123eda2972c82f4c505525b0ed461ac9339baa8a29becfe9f2a81111d"))
    spec_file=source/"t30-giraffe.fits"
    check(spec_file,spectro["spectrumSha256"])
    header=fits.getheader(spec_file,0)
    fiber=SkyCoord(header["RA"]*u.deg,header["DEC"]*u.deg)
    diameter=float(fits.getheader(spec_file,1)["APERTURE"]*3600)
    if abs(diameter-spectro["spectrumMetadata"]["apertureArcsec"])>1e-10:
        raise ValueError("Spectroscopic aperture differs")
    acq_rows=json.loads(check(image_root/"acquisizione.json","1c6f22073eb77e8f171debc524366f69d71c330a2b1d657e61966c72505b2405"))
    astro={
        "01":("BKL046-N11B-ACS-Gaia-astrometria-assoluta-20261203","198b56218149eab347f4e6650ff1e93e3e604a7c25754d590a3dd0a826f43368"),
        "02":("BKL046-N11B-ACS-Gaia-controllo-visita02-20261203","284894f8f29a15eee1d5311f16f0bd23dd04e73f7c09c73a5ff9a54ff09c0910"),
    }
    shifts={}
    for visit,(folder,digest) in astro.items():
        validated=json.loads(check(archive/folder/"riscontro.json",digest))
        if not validated["observed"]["predeclaredGatePassed"]:
            raise ValueError("Held-out astrometric approval is missing")
        shifts[visit]=np.mean([fold["shiftPixels"] for fold in validated["observed"]["folds"]],axis=0)
    ref_file=image_root/"hst_9419_01_acs_wfc_f550m-SCI.fits"
    check(ref_file,cutmap["hst_9419_01_acs_wfc_f550m","SCI"]["sha256"])
    ref=WCS(fits.getheader(ref_file)).celestial
    scale=.025
    ay,ax=np.mgrid[-25:26,-25:26]*scale
    keep=np.hypot(ax,ay)<=diameter/2
    xs,ys=ax[keep],ay[keep]
    offsets=((0.,0.),(.25,0.),(-.25,0.),(0.,.25),(0.,-.25))
    points=[fiber.spherical_offsets_by((xs+dx)*u.arcsec,(ys+dy)*u.arcsec) for dx,dy in offsets]
    variants={"nominal":{v:points for v in shifts},"gaiaOffset":{}}
    for visit,d in shifts.items():
        variants["gaiaOffset"][visit]=[]
        for grid in points:
            x,y=ref.world_to_pixel(grid)
            variants["gaiaOffset"][visit].append(ref.pixel_to_world(x+d[0],y+d[1]))

    def passband_matrix(velocity):
        wave_lines=np.array([6549.86,6564.61,6585.27])*(1+velocity/299792.458)
        matrix=[]
        for band in filters:
            wave,weighted,norm,slope=curvemap[band]
            r=np.interp(wave_lines,wave,weighted,left=0,right=0)/norm
            matrix.append([1.,slope,50.*r[1],50.*(r[2]+r[0]/2.96)])
        if np.linalg.cond(matrix)>30:
            raise ValueError("Unreliable decomposition matrix")
        return np.linalg.inv(matrix)

    samples={}
    seeings=(.6,1.,1.4)
    for visit in shifts:
        for band in filters:
            filename=f"hst_9419_{visit}_acs_wfc_{band.lower()}.fits"
            entry=next(row for row in acq_rows if row["name"]==filename)
            path=image_root/filename
            with path.open("rb") as stream:
                digest=file_digest(stream,"sha256").hexdigest()
            if path.stat().st_size!=entry["bytes"] or digest!=entry["sha256"]:
                raise ValueError(f"Original mosaic differs: {filename}")
            with fits.open(path,memmap=True) as hd:
                sci=hd["SCI"]
                wht=hd["WHT"]
                wcs=WCS(sci.header).celestial
                x,y=map(lambda value:round(float(value)),wcs.world_to_pixel(fiber))
                cut=(slice(y-96,y+97),slice(x-96,x+97))
                counts=np.asarray(sci.section[cut],dtype=float)
                weight=np.asarray(wht.section[cut],dtype=float)
                if counts.shape!=(193,193) or weight.shape!=counts.shape or sci.header["BUNIT"]!="ELECTRONS/S":
                    raise ValueError("Unusable mosaic stamp or units")
                scales=proj_plane_pixel_scales(wcs)*3600
                converter=float(sci.header["PHOTFLAM"])/float(np.prod(scales))
            valid=np.isfinite(counts)&np.isfinite(weight)&(weight>0)
            for seeing in seeings:
                sigma=seeing/2.354820045/scales[::-1]
                denominator=gaussian_filter(valid.astype(float),sigma,mode="constant",truncate=5.)
                smoothed=gaussian_filter(np.where(valid,counts,0.),sigma,mode="constant",truncate=5.)
                flux=np.divide(smoothed,denominator,out=np.full_like(smoothed,np.nan),where=denominator>0)*converter
                for label,definition in variants.items():
                    for i,grid in enumerate(definition[visit]):
                        nx,ny=wcs.world_to_pixel(grid)
                        coords=[ny-(y-96),nx-(x-96)]
                        support=map_coordinates(denominator,coords,order=1,mode="constant",cval=0,prefilter=False)
                        out=map_coordinates(flux,coords,order=1,mode="constant",cval=np.nan,prefilter=False)
                        samples[visit,band,seeing,label,i]=np.where(support>=.995,out,np.nan)

    prior_path=archive/"BKL046-N11B-ACS-GIRAFFE-fibra-t30-20261203"/"riscontro.json"
    baseline=json.loads(check(prior_path,"d718b5aa8a66ace0015e1d980449a7e102c539f4cefdbceb1aa86d4b5d21e670"))
    expected={(r["visit"],r["seeingAddedArcsec"],r["pointingMode"],tuple(r["fiberOffsetArcsec"]),
               r["modelVelocityKmPerS"]):r for r in baseline["rows"]}
    observed=float(next(row for row in spectro["uncalibratedRatios"] if row["halfWindowNm"]==.10)["nii6583OverHalphaCountRatio"])

    def ratio(physical):
        if physical[0]<=0:
            raise ValueError("Nonpositive H-alpha flux in the sensitivity case")
        return float(physical[1]/physical[0])

    def single_band_scale(total, contributions, target):
        changes={}
        for band,vector in zip(filters,contributions.T,strict=True):
            divisor=vector[1]-target*vector[0]
            if abs(divisor)<1e-25:
                changes[band]=None
                continue
            delta=float((target*total[0]-total[1])/divisor)
            if delta<=-1 or (total[0]+delta*vector[0])<=0:
                changes[band]=None
                continue
            np.testing.assert_allclose(ratio(total+delta*vector),target,rtol=0,atol=1e-10)
            changes[band]=delta
        return changes

    scenarios=[]
    checks=0
    for velocity in (275.,299.,325.):
        inverse=passband_matrix(velocity)
        for seeing in seeings:
            for label in variants:
                for i,offset in enumerate(offsets):
                    limits={}
                    for visit in shifts:
                        layer=np.asarray([samples[visit,band,seeing,label,i] for band in filters])
                        good=np.isfinite(layer).all(axis=0)
                        if float(good.mean())<.98:
                            raise ValueError("Comparison support differs")
                        contribution=inverse[2:]*layer[:,good].sum(axis=1)*50.*scale**2
                        total=contribution.sum(axis=1)
                        reference=expected[visit,seeing,label,offset,velocity]
                        np.testing.assert_allclose(total,reference["integratedModelHalphaAndNii"],atol=1e-24,rtol=1e-10)
                        np.testing.assert_allclose(ratio(total),ratio(total*1.02),rtol=0,atol=1e-14)
                        checks+=1
                        limits[visit]=(total,contribution)

                    results={}
                    for current,other in (("01","02"),("02","01")):
                        total,contribution=limits[current]
                        target=ratio(limits[other][0])
                        corners=[]
                        for signs in itertools.product((-1.,1.),repeat=len(filters)):
                            trial=contribution@(1+.02*np.asarray(signs))
                            corners.append(ratio(trial))
                        results[current]=dict(original=ratio(total),bandContributions={
                            band:contribution[:,j].tolist() for j,band in enumerate(filters)},
                            gainOffsetForOtherVisit=single_band_scale(total,contribution,target),
                            gainOffsetForSpectralCountRatio=single_band_scale(total,contribution,observed),
                            ratioRangeIndependentTwoPercent=[min(corners),max(corners)])
                    first,second=(results[v]["ratioRangeIndependentTwoPercent"] for v in shifts)
                    comparisons=(max(first[0],second[0])<=min(first[1],second[1]))
                    difference=limits["02"][1]-limits["01"][1]
                    scenarios.append(dict(seeingAddedArcsec=seeing,pointingMode=label,fiberOffsetArcsec=offset,
                                          modelVelocityKmPerS=velocity,visits=results,
                                          visit02Minus01BandContributions={
                                              band:difference[:,j].tolist() for j,band in enumerate(filters)},
                                          modelRangesOverlapUnderTwoPercent=comparisons))
    result=dict(schema="BKL046_N11B_T30_FIBER_BAND_GAIN_DIAGNOSTIC_V1",baselineCasesReproduced=checks,
                spectralCountRatioUsedOnlyAsNumericalTarget=observed,independentGainFraction=.02,
                scenarios=scenarios,absoluteFluxQualified=False,nativeExecutions=0)
    with (directory/"riscontro.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()