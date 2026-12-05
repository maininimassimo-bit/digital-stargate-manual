from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET


def pinned(path, expected):
    value=path.read_bytes()
    if sha256(value).hexdigest()!=expected:
        raise ValueError(f"Different source {path.name}")
    return value


def main():
    directory,runtime,archive=map(Path,sys.argv[1:])
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy.coordinates import SkyCoord,get_body_barycentric_posvel
    from astropy.io.fits import getheader
    from astropy.time import Time
    from astropy import units as u

    channel_sha="3d27fd2459ea2d82e3454b83b1213cf292d2a80e3cf93cc38b61b99250966846"
    channel=pinned(archive/"BKL046-30Dor-MUSE-canali-Halpha-20261203"/"riscontro.json",channel_sha)
    patch,=[r for r in json.loads(channel)["rows"] if r["pixel"]==[224,288]]
    baseline=pinned(archive/"BKL046-30Dor-MUSE-cubo-ESO-20261203"/"riscontro.json",
                    "a7e6a4e3f35bfe8caf20e24a3b512e8798484a202551790875e00f65a7bf543d")
    region,=[r for r in json.loads(baseline)["rows"] if r["musePixel"]==patch["pixel"]]
    if region["fits"]["ha"]["status"]!="FIT_FAILED" or patch["spaxels"]!=25:
        raise ValueError("Unexpected local profile provenance")
    los_axis=SkyCoord(ra=region["ra"]*u.deg,dec=region["dec"]*u.deg).cartesian.xyz.value
    c=299792.458
    ha_air,ha_vac=6562.80,6564.61
    reference=ha_air*(1+patch["n6583VelocityKmS"]/c)
    wavelengths=np.asarray(patch["wavelength"])
    residual=np.asarray(patch["summedResidual"])
    channel_width=float(np.median(np.diff(wavelengths)))
    if not np.allclose(np.diff(wavelengths),channel_width,rtol=0,atol=1e-8):
        raise ValueError("Unexpected spectral sampling")
    pc=archive/"BKL046-30Dor-WFPC2-passabanda-20261203"
    wfc=archive/"BKL046-30Dor-MUSE-righe-passabande-20261203"
    dec=archive/"BKL046-30Dor-passabande-N662-F656N-20261203"
    curves={}
    for key,leaf,digest in [
        ("WFPC2-PC1","WFPC2-PC.F656N.raw","a526e3871b53f71b1ba35570da25a2d3f9d2dd287b67a86ea97c7e21a9c7cf72"),
        ("WFPC2-WF4","WFPC2-WF.F656N.raw","f2e19516b25d63055ba213d28b370bda137dd680de0e5349faaf4de12facc825"),
    ]:
        table=ET.fromstring(pinned(pc/leaf,digest))
        curves[key]=[tuple(float(v.text) for v in row) for row in table.findall(".//{*}TR")]
    wfc_raw=pinned(wfc/"wfc3_uvis2_f656n.txt","8b9274e985268cdc807409fcbeaca9d61659ca45177e9c01c514994d4aae59c3")
    dec_raw=pinned(dec/"n662.txt","5e47fc9e5674e00861e941bd106fab202dd47379f81a84761248e3ef5aa77ee6")
    curves["WFC3-UVIS2"]=[tuple(map(float,line.split())) for line in wfc_raw.decode().splitlines() if not line.startswith("#")]
    curves["DECam-N662"]=[tuple(map(float,line.split())) for line in dec_raw.decode().splitlines()[2:]]
    tables={key:np.array(sorted((x,y) for x,y in rows if 6500<=x<=6650)).T for key,rows in curves.items()}
    for key,(wave,tp) in tables.items():
        if not (np.all(np.diff(wave)>0) and np.all(tp>=0)):
            raise ValueError(f"Invalid bandpass {key}")
    def through(key, wave):
        axis,tp=tables[key]
        if np.min(wave)<axis[0] or np.max(wave)>axis[-1]:
            raise ValueError(f"Out-of-table wavelengths {key}")
        return wave*np.interp(wave,axis,tp)
    def earth(mjd):
        vec=get_body_barycentric_posvel("earth",Time(mjd,format="mjd",scale="utc"),ephemeris="builtin")[1].xyz.to_value(u.km/u.s)
        return float(np.dot(vec,los_axis))
    pc_measure=json.loads((archive/"BKL046-30Dor-WFPC2-FITS-20261203"/"copertura-fits.json").read_bytes())["exposures"]
    ephemeris={"WFPC2":[(name,earth(e["mjd"]+e["exptime"]/172800)) for name,e in pc_measure.items()]}
    wfc_folder=archive/"BKL046-F656N-30Dor-visite-riservate-v708"
    wfc_items=json.loads(pinned(wfc_folder/"ingressi.json","84881cbc0167e8b2daf0e0843bd4d43a2c984c4e8a7ff2d6d81c91de799e4ec0"))
    ephemeris["WFC3"]=[]
    for row in wfc_items:
        h=getheader(wfc_folder/row["file"])
        if (h["INSTRUME"],h["PROPOSID"],h["FILTER"],h["ROOTNAME"].lower())!=("WFC3",11360,"F656N",row["root"]):
            raise ValueError("Unexpected WFC3 identity")
        ephemeris["WFC3"].append((row["root"],earth((h["EXPSTART"]+h["EXPEND"])/2)))
    ephemeris["DECam"]=[("observer-scenario",0.)]
    rest_air={"n6548":6548.05,"n6583":6583.45}
    rest_vac={"n6548":6549.86,"n6583":6585.27}
    values=[]
    for key in curves:
        group=key.split("-")[0]
        additional=(-31,0,31) if group=="DECam" else (-8,0,8)
        conventions=("air","vacuum") if group=="DECam" else ("vacuum",)
        for (observation,observer),perturbation,convention,window in product(ephemeris[group],additional,conventions,(2.5,3.75,5.0)):
            include=np.abs(wavelengths-reference)<=window
            rest,ratio=(rest_air,1.) if convention=="air" else (rest_vac,ha_vac/ha_air)
            delay=1-(observer+perturbation)/c
            ref=reference*ratio*delay
            weighted_ha=float(channel_width*np.sum(residual[include]*through(key,wavelengths[include]*ratio*delay)))
            unweighted_ha=float(channel_width*np.sum(residual[include]))
            line_nii=0.
            for line,rest_wave in rest.items():
                measured=region["fits"][line]
                assert measured["status"]=="MEASURED"
                center=rest_wave*(1+(measured["barycentricVelocityKmS"]-observer-perturbation)/c)
                line_nii+=float(measured["integratedFluxInCubeUnits"]*through(key,center))
            if min(weighted_ha,unweighted_ha)<=0:
                raise ValueError("Nonpositive H-alpha normalization")
            values.append(dict(profile=key,observation=observation,observerPerturbationKmS=perturbation,
                               curveConvention=convention,integrationHalfWidthAngstrom=window,
                               profileToSingleLineResponse=weighted_ha/(unweighted_ha*float(through(key,ref))),
                               niiPercentOfWeightedHa=100*line_nii/weighted_ha))
    result=dict(schema="BKL046_30DOR_EMPIRICAL_HALPHA_BANDPASS_RESPONSE_V1",pixel=patch["pixel"],
                channelReportSha256=channel_sha, results=values, noGaussianHaFitUsed=True,
                empiricalHaFluxPhysicallyQualified=False,backgroundContrastPredicted=False,nativeExecutions=0)
    with (directory/"riscontro.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")
    for profile in curves:
        rows=[r for r in values if r["profile"]==profile]
        print(profile,len(rows),[(min(r[k] for r in rows),max(r[k] for r in rows))
                            for k in ("profileToSingleLineResponse","niiPercentOfWeightedHa")])


if __name__=="__main__":
    main()
