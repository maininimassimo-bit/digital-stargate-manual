"""Bind the local WHAM velocity profile and ESO spectroscopic coverage to the M20 support."""
import csv
from hashlib import file_digest
from io import StringIO
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET


HERE=Path(__file__).resolve().parent
WHAM="BKL046-WHAM-velocita-IC1805-IC1396-v1/wham-kinematics.fits"
GRID="BKL046-ZTF-M20-Riferimenti-r-Inventario-20261207/copertura.py"
VECTORS="BKL046-M20-NB659-Segmento-C-20261207/segmenti.json"
MODEL="BKL046-M20-NB659-Segmento-C-20261207/riscontro.json"
RED="BKL046-M20-VPHAS-Risposta-Halpha-20261207/r_SDSS.xml"
PINS={
    WHAM:"c0395f4a100b513e42250e50abe2a178d4984b15da1d4d781104e167b37ac8fc",
    GRID:"4a7f164a0f614ac9ff94d1f59df9f7e9df3d9b2bd3f764975b86ff1ebe1ae8cd",
    VECTORS:"893d5e55c3f32eee9e3c496f2adc720ac869db6c3fcdce87a78eec810d82eb65",
    MODEL:"18f337db1fd984aaa92052220f4f9495a8e0e84c7ee267806295834251b5dd5e",
    RED:"90d955118eca352468cf463ed7f215535c343af7c62db1f0c2a2528c630630e6",
    "eso.csv":"a522335deed8882832f5abf4a2e9713e18506359d0cb1c472f94e7f5175712dd",
    "eso.adql":"749d9786960431ad3f028ceeb0b11d9c5c6ce4a45c8f99f594b245f58ddb5e22",
    "eso-cubi.csv":"e0ab18acf2be169845954b554515c7c5f48f2a989725cb1969d185a8aaab6737",
    "eso-cubi.adql":"837201163e6b3b0582e5c0f3163ea6253802498f0a8351edcc81421a0e9ed150",
    "ha.fits":"a8f2f0477ae6b523c1a83b1ec0981decbd4e67a52e9d3f5697b710abdfc9a3f1",
    "r.fits":"7a0378e5fda26e20bc933bfc0184a45be69801afc51d3f7a7e7af9a4f9316be3",
}
HOOK="        old_distance={label:float(center.separation(SkyCoord(*value,unit=u.deg)).deg)"


def need(condition,reason):
    if not condition:
        raise ValueError(reason)


def pinned(base,name):
    path=base/name
    with path.open("rb") as stream:
        need(file_digest(stream,"sha256").hexdigest()==PINS[name],"SOURCE:"+name)
    return path


def rows(name):
    return list(csv.DictReader(StringIO(pinned(HERE,name).read_text(encoding="utf-8-sig"))))


def main(root,work,assets):
    source=pinned(root,GRID).read_text(encoding="utf-8-sig")
    need(source.count(HOOK)==1,"FROZEN_GRID_HOOK")
    result={}

    def compare(np,tools,base,xs,ys,sky):
        from astropy import units as u
        from astropy.coordinates import FK4, EarthLocation, SkyCoord
        from astropy.time import Time
        from astropy.utils import iers
        iers.conf.auto_download=False
        fits=tools["fits"]
        center=SkyCoord(269.8563740082,-24.6630973855,unit="deg")
        direct=rows("eso.csv")
        nearby=rows("eso-cubi.csv")
        need(not direct and len(nearby)==44 and all(r["instrument_name"]=="MUSE" for r in nearby),
             "ESO_QUERY_SCOPE")
        eso_center=SkyCoord([float(r["s_ra"]) for r in nearby],
                            [float(r["s_dec"]) for r in nearby],unit="deg")
        distances=center.separation(eso_center).deg
        nearest=int(np.argmin(distances))
        for name in ("eso.adql","eso-cubi.adql"):
            pinned(HERE,name)
        with fits.open(pinned(root,WHAM),memmap=True) as hdus:
            table=hdus["WHAM_SS"]
            need(table.columns["DATA"].unit=="RAYLEIGH/(KM/S)","WHAM_DATA_UNIT")
            data=table.data
            coords=SkyCoord(data["GAL-LON"],data["GAL-LAT"],unit="deg",frame="galactic")
            distance=center.separation(coords).deg
            selected=np.where((distance<=.75)&(~data["STAR"])&(data["ERROR"]>0))[0]
            need(len(selected)==2,"WHAM_POINTINGS")
            spectra=[]
            for k in sorted(selected,key=lambda j:distance[j]):
                row=data[k]
                v=np.asarray(row["VELOCITY"],dtype=float)
                signal=np.asarray(row["DATA"],dtype=float)
                variance=np.asarray(row["VARIANCE"],dtype=float)
                valid=np.isfinite(v)&np.isfinite(signal)&np.isfinite(variance)&(variance>0)
                v,signal=v[valid],signal[valid]
                order=np.argsort(v)
                v,signal=v[order],signal[order]
                spectra.append((int(row["BLOCK"]),int(row["POINTING"]),coords[k],
                                float(distance[k]),v,signal,float(row["INTEN"])))
        apex=SkyCoord("18h","+30d",frame=FK4(equinox=Time("B1900"))).icrs
        solar=20*np.cos(center.separation(apex).radian)
        lsr_correction={}
        for band in ("ha","r"):
            with fits.open(pinned(assets,band+".fits")) as exposure:
                h=exposure[0].header
                when=Time(h["DATE-OBS"])+float(h["EXPTIME"])*.5*u.s
                location=EarthLocation.from_geodetic(h["ESO TEL GEOLON"]*u.deg,h["ESO TEL GEOLAT"]*u.deg,
                                                     h["ESO TEL GEOELEV"]*u.m)
                vel=center.radial_velocity_correction(kind="heliocentric",obstime=when,location=location).to_value(u.km/u.s)
                lsr_correction[band]=float(vel+solar)
        vectors=json.loads(pinned(root,VECTORS).read_bytes())
        h_lam,h_resp=np.asarray(vectors["curves"]["C"]["points"]).T
        r_table=ET.fromstring(pinned(root,RED).read_bytes()).find(".//{*}TABLE")
        r_lam,r_resp=np.asarray([[float(c.text) for c in row]
                               for row in r_table.findall(".//{*}TABLEDATA/{*}TR")]).T
        model=json.loads(pinned(root,MODEL).read_bytes())
        nominal=model["summaries"]["publishedSegmentC"]["nominal"]
        ratio_zero=nominal["fractionLineRemovedByContinuumMatchedScaling"]/nominal["modeledNbPerRContinuum"]

        def photon_response(lam,response,velocity,shift=0):
            w=6562.8*(1+velocity/299792.458)
            return w*np.interp(w,lam+shift,response)

        output=[]
        for block,pointing,coord,d,v,spec,released in spectra:
            coverage=coord.separation(sky).deg<=.5
            by_aperture={}
            for key,case in base["cases"].items():
                width=int(key.split("/")[-1].removesuffix("px"))
                selected=tools["filament"](xs,ys,case["centerXY"],width)>=np.exp(-2.)
                by_aperture[key]=dict(cells=int(selected.sum()),
                                      cellsAtLeast20of25=int((selected & (coverage.sum(axis=1)>=20)).sum()))
            windows={}
            for window in (60,75):
                use=(v>-window)&(v<window)
                need(v[0]<-window<window<v[-1],"WINDOW_BOUNDS")
                grid=np.r_[-window,v[use],window]
                need((np.diff(grid)>0).all() and np.diff(grid).max()<4.25,"WINDOW_GAP")
                intensity=np.interp(grid,v,spec)
                positive=intensity.clip(min=0)
                normalization=float(np.trapezoid(positive,grid))
                center_lsr=float(np.trapezoid(positive*grid,grid)/normalization)
                ratio={}
                for shift in (-9.1,0,7.9):
                    hv=photon_response(h_lam,h_resp,grid-lsr_correction["ha"],shift)
                    rv=photon_response(r_lam,r_resp,grid-lsr_correction["r"])
                    h_mean=np.trapezoid(positive*hv,grid)/normalization
                    r_mean=np.trapezoid(positive*rv,grid)/normalization
                    relative=(r_mean/h_mean)/(photon_response(r_lam,r_resp,0)/photon_response(h_lam,h_resp,0))
                    ratio[str(shift)]=float(ratio_zero*relative)
                windows[str(window)]=dict(
                    positiveWeightCentroidLsrKmS=center_lsr,positiveIntegralRayleigh=normalization,
                    signedIntegralRayleigh=float(np.trapezoid(intensity,grid)),
                    nonPositiveIntegralFraction=float(np.trapezoid(positive-intensity,grid)/normalization),
                    rPerNbLineAduByNarrowBandShift=ratio)
            output.append(dict(block=block,pointing=pointing,angularSeparationDegrees=d,
                               originallyReleasedRayleigh=released,centerInNominalBeam=d<=.5,
                               beamCoverage=by_aperture,windows=windows))
        result.update(
            exactEsoSearchProducts=len(direct),nearbyEsoCubes=len(nearby),
            nearestEsoCube=dict(id=nearby[nearest]["dp_id"],target=nearby[nearest]["target_name"],
                                centerSeparationDegrees=float(distances[nearest])),
            lsrToTopocentricSubtractedKmS=lsr_correction,segmentCMonochromaticHalphaRatio=ratio_zero,beams=output,
        )

    scope=dict(__name__="m20_wham_control",compare=compare)
    source=source.replace(HOOK,"        compare(np,tools,base,xs,ys,sky)\n"+HOOK)
    exec(compile(source,str(root/GRID),"exec"),scope)
    scope["main"](root,work)
    need(len(result["beams"])==2 and sum(x["centerInNominalBeam"] for x in result["beams"])==1,"BEAM_REPLAY")
    return dict(schema="BKL046_M20_WHAM_VELOCITY_ANCHOR_V1",pins=PINS,result=result,
                fieldResolvedNiiMeasurement=False,matchedAngularResponse=False,
                scientificClosures=0,nativeExecutions=0)


if __name__=="__main__":
    report=main(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]))
    with Path(sys.argv[4]).open("x",encoding="utf-8",newline="\n") as stream:
        json.dump(report,stream,sort_keys=True,indent=2,allow_nan=False)
        stream.write("\n")
