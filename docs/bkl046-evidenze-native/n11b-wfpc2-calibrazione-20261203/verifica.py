from hashlib import file_digest
from itertools import product
import json
from pathlib import Path
import sys
from urllib.parse import urlencode


PINS = {
    "u3me0101r_c3m.fits":"079f696a28eacf600fc0d48c9c90138373f9f9b6ab76d1af93f6df5232be2dac",
    "u3me0101r_c3t.fits":"a39a6eaa1e8c5b8d9a701ebb8c03b1f9be0713e1d9600c041df5388cbac4961d",
    "u3me0102r_c3m.fits":"9eed0bbd0108ee8b4e6a80ff2a211203e984ce41cae55c8b56c25dd3d6c99162",
    "u3me0102r_c3t.fits":"69360f9f357ad409bd486024ea9f8cf1aa95c1c314d7885f3a81a8880f43e3e5",
}


def pinned(path, expected):
    with path.open("rb") as stream:
        if file_digest(stream,"sha256").hexdigest()!=expected:
            raise ValueError(f"Different source {path.name}")
    return path


def main():
    directory,runtime,archive=map(Path,sys.argv[1:])
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy import units as u
    from astropy.coordinates import SkyCoord,get_body_barycentric_posvel
    from astropy.io import fits
    from astropy.time import Time
    from astropy.wcs import WCS
    from astropy.wcs.utils import proj_plane_pixel_scales
    from astropy.constants import c,h

    frozen=archive/"BKL046-N11B-WFPC2-pose-separate-20261203"
    baseline=json.loads(pinned(frozen/"riscontro.json","5410222875b2c55d123cfda742053d161736db90a99543fd89c29a6728481d67").read_bytes())
    for name,pin in PINS.items():
        pinned(directory/name,pin)
    hc=(h*c).to_value(u.erg*u.AA)
    collecting_area_cm2=np.pi*120.0**2
    sky=SkyCoord(ra=74.2*u.deg,dec=-66.405*u.deg)
    speed=c.to_value(u.km/u.s)
    projection=sky.cartesian.xyz.value
    readonly_curves={}
    assets=[]
    for root,item in baseline["assets"].items():
        image=pinned(frozen/item["name"],item["sha256"])
        with fits.open(image,checksum=True) as hdus:
            hdr=hdus[0].header
            chip=hdus["SCI",3]
            if (hdr["PROPOSID"],hdr["FILTNAM1"],chip.header["PHOTMODE"])!=(6698,"F656N","WFPC2,3,A2D7,F656N,,CAL"):
                raise ValueError("Unexpected detector photometric mode")
            if hdr["PHOTTAB"]!=root+"_c3t.fits":
                raise ValueError("Unexpected PHOTTAB for this science exposure")
            photflam=float(chip.header["PHOTFLAM"])
            plane=WCS(chip.header,hdus).celestial
            projected_area=float(np.prod(proj_plane_pixel_scales(plane)*3600.))
            px,py=plane.world_to_pixel(sky)
            right,left=plane.pixel_to_world(px+.5,py),plane.pixel_to_world(px-.5,py)
            up,down=plane.pixel_to_world(px,py+.5),plane.pixel_to_world(px,py-.5)
            offsets=[right.spherical_offsets_to(left),up.spherical_offsets_to(down)]
            local_area=abs(float(np.linalg.det([[a.arcsec,b.arcsec] for a,b in offsets])))
            observer=Time((hdr["EXPSTART"]+hdr["EXPEND"])/2,format="mjd",scale="utc")
            earth=get_body_barycentric_posvel("earth",observer,ephemeris="builtin")[1].xyz.to_value(u.km/u.s)
            earth_radial=float(np.dot(earth,projection))
        with fits.open(directory/(root+"_c3m.fits")) as m, fits.open(directory/(root+"_c3t.fits")) as t:
            one,two=m[1].data,t[1].data
            if one.names!=two.names or any(not np.array_equal(one[key],two[key]) for key in one.names):
                raise ValueError("PHOTTAB representations differ")
            wave=np.asarray(one["WAVELENGTH"],dtype=float)
            throughput=np.asarray(one["THROUGHPUT_3"],dtype=float)
        if not (np.all(np.diff(wave)>0) and np.all(np.isfinite(throughput)) and np.min(throughput)>=0.):
            raise ValueError("Unexpected throughput grid")
        integral=float(np.trapezoid(wave*throughput,wave))
        reconstructed=hc/collecting_area_cm2/integral
        if not np.isclose(reconstructed,photflam,rtol=3e-4):
            raise ValueError("Chip response fails preceding PHOTFLAM consistency check")
        readonly_curves[root]=wave,throughput,photflam,integral,projected_area,local_area,earth_radial
        assets.append(dict(root=root,photflam=photflam,reconstructedPhotflam=reconstructed,responseMatch=True,
                           tablesMatchExactly=True,projectedAreaArcsec2=projected_area,localAreaArcsec2=local_area,
                           earthBarycentricLineOfSightKmS=earth_radial))

    decam=archive/"BKL046-30Dor-passabande-N662-F656N-20261203"/"n662.txt"
    dw,dt=np.loadtxt(pinned(decam,"5e47fc9e5674e00861e941bd106fab202dd47379f81a84761248e3ef5aa77ee6"),skiprows=2).T
    # The published conversion is nominal H-alpha-equivalent surface brightness.
    decam_nominal=2.4e-18/.27**2
    hst_vacuum=np.array([6549.86,6564.61,6585.27])
    decam_air=np.array([6548.05,6562.80,6583.45])
    scenarios=[]
    for row in baseline["rows"]:
        if row["excludedQuadrant"] is not None or not row["passes"]:
            continue
        for (root,curve), signal in zip(readonly_curves.items(),row["hstCountsPerSecond"],strict=True):
            wave,t,flam,integral,nominal_area,local_area,earth=curve
            for bulk,orbital,ground,ratio,area_choice in product(
                    (250.,300.,350.),(-8.,0.,8.),(-30.,0.,30.),(0.,.03,.05,.07),("local","wcs_reference")):
                hst_lam=hst_vacuum*(1+(bulk-earth-orbital)/speed)
                decam_lam=decam_air*(1+(bulk-ground)/speed)
                weights=np.array([ratio/2.96,1.,ratio])
                hresp=np.interp(hst_lam,wave,t)*hst_lam
                dresp=np.interp(decam_lam,dw,dt)*decam_lam
                area=local_area if area_choice=="local" else nominal_area
                hst_sb=float(signal*flam*integral/np.dot(weights,hresp)/area)
                decam_ref=float(row["published"]*decam_nominal)
                decam_corr=float(decam_ref*dresp[1]/np.dot(weights,dresp))
                scenarios.append(dict(tile=row["tile"],radius=row["radius"],root=root,
                                      bulkKmS=bulk,hstOrbitalKmS=orbital,decamObserverKmS=ground,
                                      line6583ToHalpha=ratio,area=area_choice,
                                      hstNominalLineSurfaceBrightness=hst_sb,
                                      decamPublishedEquivalentSurfaceBrightness=decam_ref,
                                      decamLineMixtureSensitivity=decam_corr,
                                      hstToDecamAbsRatio=abs(hst_sb/decam_corr)))
    if len(scenarios)!=1728:
        raise ValueError("Unexpected photometric scenario coverage")
    summary=[]
    for radius in (3,5):
        for tile in ("LMC_c01_T11","LMC_c01_T12"):
            group=[r for r in scenarios if r["tile"]==tile and r["radius"]==radius]
            summary.append(dict(tile=tile,radius=radius,ratioRange=[
                min(r["hstToDecamAbsRatio"] for r in group),max(r["hstToDecamAbsRatio"] for r in group)],
                decamNominal=group[0]["decamPublishedEquivalentSurfaceBrightness"],
                hstRange=[min(r["hstNominalLineSurfaceBrightness"] for r in group),
                          max(r["hstNominalLineSurfaceBrightness"] for r in group)]))
    report=dict(schema="BKL046_N11B_NOMINAL_PHOTOMETRIC_SCALE_SENSITIVITY_V1",
                archiveAssets={name:dict(sha256=pin,url="https://mast.stsci.edu/api/v0.1/Download/file?"+
                               urlencode({"uri":"mast:HST/product/"+name})) for name,pin in PINS.items()},
                exposures=assets,summary=summary,scenarios=scenarios,
                relativeResponseConvention="WFPC2 vacuum wavelengths; DECam curve evaluated at air line wavelengths as sensitivity only",
                localContinuumRemovedFromHst=False,spatiallyConstantLineRatiosAssumed=True,
                physicalFluxQualified=False,nativeExecutions=0)
    with (directory/"riscontro.json").open("x", encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")
    print(json.dumps({"exposures":assets,"results":summary},indent=2))


if __name__=="__main__":
    main()

