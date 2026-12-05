from hashlib import sha256
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET


def checked(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Frozen input differs: {path.name}")
    return raw


def main():
    directory,runtime,archive=map(Path,sys.argv[1:])
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy import constants as c, units as u
    from astropy.io import fits

    bands=("F658N","F660N")
    image_root=archive/"BKL046-N11B-HST-copertura-continuo-20261203"
    entries=json.loads(checked(image_root/"passabande.json","b9606c2680b427bbecd127d4264c744d11e8811870248600d2c45b584ad46580"))
    curves={}
    for entry in entries:
        band=Path(entry["name"]).stem
        if band not in bands:
            continue
        xml=ET.fromstring(checked(image_root/entry["name"],entry["sha256"]))
        wave,transmission=np.asarray([[float(value.text) for value in row]
                                      for row in xml.findall(".//{*}TR")]).T
        if np.any(np.diff(wave)<=0) or not np.isfinite(transmission).all() or np.any(transmission<0):
            raise ValueError("Malformed passband")
        response=transmission*wave
        curves[band]=(wave,response,np.trapezoid(response,wave))

    def line_response(band,wavelength):
        wave,response,norm=curves[band]
        return float(np.interp(wavelength,wave,response,left=0,right=0)/norm)

    def smooth_response(band,slope):
        wave,response,norm=curves[band]
        return float(np.trapezoid(response*(wave/6564.61)**slope,wave)/norm)

    spatial_path=archive/"BKL046-N11B-F660N-scala-spaziale-20261203"/"riscontro.json"
    spatial=json.loads(checked(spatial_path,"06acd30bf6c3add43db77f0099a5a98b7a8821a8fd18eb527792cdad06cde5cf"))
    grid=[row for row in spatial["rows"] if row["data"] and not row["isMainScienceCenter"]]
    if len(grid)!=87:
        raise ValueError("Unexpected spatial comparison support")
    delta=np.asarray([[row["data"]["byVisit"][b.lower()]["02"]-row["data"]["byVisit"][b.lower()]["01"]
                       for b in bands] for row in grid])
    if not (delta>0).all():
        raise ValueError("Nonpositive band difference in an aperture")
    obs_ratio=delta[:,1]/delta[:,0]

    geocoronal_rows=[]
    h_alpha_vacuum_angstrom=6564.61
    at=h_alpha_vacuum_angstrom*u.AA
    rayleigh_cgs=(1e6/(4*np.pi)*u.photon/(u.cm**2*u.s*u.sr)*
                  (c.h*c.c/at).to(u.erg)/u.photon).to_value(u.erg/(u.cm**2*u.s*u.arcsec**2))
    for velocity in (-50.,0.,50.):
        w=h_alpha_vacuum_angstrom*(1+velocity/299792.458)
        response=[line_response(band,w) for band in bands]
        expected_ratio=response[1]/response[0]
        required=delta[:,1]/(response[1]*rayleigh_cgs)
        predicted=delta[:,1]/expected_ratio
        geocoronal_rows.append(dict(hypotheticalRadialVelocityKmPerS=velocity,wavelengthVacuumAngstrom=w,
                                    responsesPerAngstrom=response,expectedExcessRatio=expected_ratio,
                                    extrapolatedF660NOnlyRequiredRayleighRange=[float(required.min()),float(required.max())],
                                    extrapolatedF660NOnlyRequiredRayleighMedian=float(np.median(required)),
                                    resultingF658NDividedByMeasuredRange=[float(np.min(predicted/delta[:,0])),
                                                                          float(np.max(predicted/delta[:,0]))]))
    continuum_rows=[]
    for slope in range(-4,5):
        continuum=[smooth_response(band,slope) for band in bands]
        continuum_rows.append(dict(powerLawSlope=slope,expectedExcessRatio=continuum[1]/continuum[0]))
    model_upper=max(row["expectedExcessRatio"] for row in geocoronal_rows+continuum_rows)
    matching=int((obs_ratio<=model_upper).sum())
    estimated_time={}
    detector=archive/"BKL046-N11B-ACS-PSF-DQ-20261203"
    exposures=json.loads(checked(detector/"acquisizione.json","a66a8e470d4a771faba4e5306c8c684994f6de2435550fe37e4d418618469bfd"))
    for item in exposures["products"]:
        if item["band"].upper() not in bands:
            continue
        hdr=fits.getheader(detector/"flc"/item["name"],0)
        estimated_time[item["name"]]={key:hdr.get(key) for key in ("EXPSTART","EXPEND","SUNANGLE","SUN_ALT","MOONANGL")}
    result=dict(schema="BKL046_N11B_EXCESS_AIRGLOW_BANDPASS_DIAGNOSTIC_V1",
                apertures=len(grid),wavelengthSystem="vacuum",rayleighHalphaErgCm2SecArcsec2=rayleigh_cgs,
                measuredBandExcessRatioRange=[float(obs_ratio.min()),float(obs_ratio.max())],
                measuredBandExcessRatioMedian=float(np.median(obs_ratio)),
                geocoronalLine=geocoronal_rows,smoothContinuum=continuum_rows,
                aperturesCompatibleWithNonnegativeCommonExcessUpperBound=matching,
                exposuresNotSimultaneous=True,environmentHeaderReadback=estimated_time,
                backgroundOriginEstablished=False,nativeExecutions=0)
    with (directory/"riscontro.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()