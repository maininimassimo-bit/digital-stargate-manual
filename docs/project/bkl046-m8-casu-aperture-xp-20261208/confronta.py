"""Separate aperture losses from the M8 CCD79 Gaia XP zero-point difference."""
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import runpy
import sys

ROOT=Path("O:/")
PINS={
    "BKL046-M8-VPHAS-GaiaXP-20261208/roster.json":"4dbea6de7d08cb126bc82d1a78c44c5330d8e6437f94b206016414bff5446388",
    "BKL046-M8-VPHAS-GaiaXP-20261208/riscontro.json":"13ef71bc3a4d355b9c79d0281b4cf628640b4f4df767b81506afa89d29464cf0",
    "BKL046-M8-MUSE-VPHAS-Stelle-20261208/verifica-stelle.py":"56c5edf0dd5c611534f49daf14d5d9737b60e12ce7f601947bc47f6a96fda3cd",
    "BKL046-M8-Trisurvey-Copertura-20261207/datalink-ha.xml":"094863ffad93533df24053a34c7c18ad36ed3463822d19e5a1e612694de822d7",
}
CATALOG_SHA="ef2ea7d83f8783395f94f7260a12fc83dca81661e83b12a8d30483d72075c87d"
MAGFAC=(.5,2**-.5,1.,2**.5,2.,2*2**.5,4.)


def need(condition,reason):
    if not condition:
        raise ValueError(reason)


def pinned(name):
    raw=(ROOT/name).read_bytes()
    need(sha256(raw).hexdigest()==PINS[name],"PIN:"+name)
    return raw


def summary(np, values):
    return [float(v) for v in np.percentile(values,[5,50,95],axis=0)] if len(values) else None


def main(raw_dir,cat_path,output):
    import xml.etree.ElementTree as ET
    prior=json.loads(pinned("BKL046-M8-VPHAS-GaiaXP-20261208/riscontro.json"))
    roster=json.loads(pinned("BKL046-M8-VPHAS-GaiaXP-20261208/roster.json"))
    name="BKL046-M8-MUSE-VPHAS-Stelle-20261208/verifica-stelle.py"
    pinned(name)
    original=runpy.run_path(str(ROOT/name))
    np,fits,WCS,SkyCoord=(original[x] for x in ("np","fits","WCS","SkyCoord"))
    expected=json.loads(original["pinned"]("BKL046-M8-Pesi-Pixel-20261207/ingressi.json"))
    for leaf in ("ha-sci.fz","ha-conf.fz"):
        original["verify"](raw_dir/leaf,expected[leaf]["sha256"])
    original["verify"](cat_path,CATALOG_SHA)
    links=ET.fromstring(pinned("BKL046-M8-Trisurvey-Copertura-20261207/datalink-ha.xml"))
    rows=[[v.text for v in t.findall("{*}TD")] for t in links.findall(".//{*}TR")]
    catalogue_link,=[r for r in rows if r[4]=="#derivation" and r[9]=="SCIENCE.SRCTBL"]
    need(catalogue_link[1].endswith("ADP.2015-05-11T10:20:02.780")
         and int(catalogue_link[7])==cat_path.stat().st_size,"DATALINK_BINDING")
    star_ids=roster["selectedIds"]
    expected_fluxes=prior["stars"]
    source_rows={o["id"]:o for o in roster["sourceList"] if o["id"] in star_ids}
    need(set(star_ids)==set(expected_fluxes)==set(source_rows),"STAR_ROSTER")
    catalog=list(csv.DictReader(StringIO(original["pinned"](
        "BKL046-M8-ZTF-Gaia-Copertura-20261207/gaia.csv").decode("ascii"))))
    with fits.open(cat_path) as casu, fits.open(raw_dir/"ha-sci.fz") as science, fits.open(raw_dir/"ha-conf.fz") as conf:
        need(casu[0].header["DATE-OBS"]==science[0].header["DATE-OBS"]==roster["dateObs"]
             and casu[23].name==science[23].name=="ESO_CCD_#79","EXPOSURE_BINDING")
        dos=casu[23].data
        ch=casu[23].header
        sh=science[23].header
        photzp=float(sh["PHOTZP"])
        need(photzp==prior["photzp"] and ch["MAGZPT"]==sh["MAGZPT"],"POINT_ZERO_BINDING")
        delta_night=float(ch["NIGHTZPT"]-ch["MAGZPT"])
        aperture_corrections=np.array([float(ch[f"APCOR{i}"]) for i in range(1,8)])
        reference=SkyCoord(dos["RA"].astype(float),dos["DEC"].astype(float),unit="rad")
        xy=WCS(sh).celestial
        scale=float(np.sqrt(abs(np.linalg.det(xy.pixel_scale_matrix))))*3600
        radii=np.array(MAGFAC)*float(ch["RCORE"])*scale
        qsky=SkyCoord([source_rows[k]["ra"] for k in star_ids],[source_rows[k]["dec"] for k in star_ids],unit="deg")
        separations=qsky[:,None].separation(reference[None,:])
        cat_idx=np.argmin(separations.arcsec,axis=1)
        seps=separations[np.arange(len(qsky)),cat_idx]
        counts={int(k):int(np.count_nonzero(cat_idx==k)) for k in cat_idx}
        vx=np.column_stack(xy.world_to_pixel(qsky))
        image=science[23].data
        weight=conf[science[23].name].data>=90
        dt=(science[0].header["MJD-OBS"]-(2457388.5-2400000.5))/365.25/3600000
        near=[r for r in catalog if r["pmra"] and r["pmdec"]]
        gaia=SkyCoord([float(r["ra"]) for r in near],[float(r["dec"]) for r in near],unit="deg")
        gaia=gaia.spherical_offsets_by(np.array([float(r["pmra"]) for r in near])*dt*original["units"].deg,
                                      np.array([float(r["pmdec"]) for r in near])*dt*original["units"].deg)
        by_star={}
        constant=original["aperture"]
        env=constant.__globals__
        for i,key in enumerate(star_ids):
            predicted=expected_fluxes[key]["ratios"]["0.0"]["expectedAdu"]
            broad={}
            record=dict(expectedAdu=predicted,gaiaG=source_rows[key]["g"],casuSeparationArcsec=float(seps[i].arcsec),enlarged=broad)
            by_star[key]=record
            idx=int(cat_idx[i])
            if seps[i].arcsec<=.9 and counts[idx]==1:
                b=dos[idx]
                values=np.array([float(b[f"Aper_flux_{m}"]) for m in range(1,8)])
                clean=(np.all(values>0) and b["Error_bit_flag"]==0 and b["Av_conf"]>=90 and b["Classification"] in (-1,-2))
                corrected=values*10**(.4*aperture_corrections)
                record["catalogue"]=dict(clean=bool(clean),sequence=int(b["Sequence_number"]),
                                          classification=int(b["Classification"]),flags=int(b["Error_bit_flag"]),
                                          adjustedApertureCounts=corrected.tolist(),
                                          countRatioAtHeaderZp=(corrected/predicted).tolist(),
                                          countRatioWithNightZp=(corrected/(predicted*10**(.4*delta_night))).tolist())
            with2,why=constant(image,weight,vx[i],scale,40000)
            known=expected_fluxes[key]["observed2_3_4"]
            need(why is None and np.max(np.abs(np.asarray(with2["fluxes"])-known))<.01,"ORIGINAL_APERTURES")
            other=np.array([leaf["source_id"]!=key for leaf in near])
            neighbor=float(np.min(qsky[i].separation(gaia[other]).arcsec))
            record["nearestCataloguedNeighbourArcsec"]=neighbor
            record["original4ArcsecRatio"]=known[2]/predicted
            for low,high in ((9.,12.),(12.,16.)):
                label=f"{int(low)}-{int(high)}"
                if neighbor<high+1.:
                    broad[label]=dict(reason="NEIGHBOUR")
                    continue
                try:
                    env["RADII"]=(4.,6.,8.)
                    env["SKY"]=(low,high)
                    measure,reason=constant(image,weight,vx[i],scale,40000)
                finally:
                    env["RADII"]=(2.,3.,4.)
                    env["SKY"]=(4.5,6.5)
                broad[label]=dict(reason=reason,fluxes=measure["fluxes"] if measure else None,
                                 ratios=[v/predicted for v in measure["fluxes"]] if measure else None)
    clean=[r["catalogue"] for r in by_star.values() if r.get("catalogue",{}).get("clean")]
    wide={}
    for mode in ("9-12","12-16"):
        retained=[r for r in by_star.values() if not r["enlarged"][mode]["reason"]]
        wide[mode]=dict(sources=len(retained),original4=summary(np,[r["original4ArcsecRatio"] for r in retained]),
                        ratios=[summary(np,[r["enlarged"][mode]["ratios"][k] for r in retained]) for k in range(3)])
    both=[r for r in by_star.values() if all(not e["reason"] for e in r["enlarged"].values())]
    pair=dict(sources=len(both),original4=summary(np,[r["original4ArcsecRatio"] for r in both]),
              nominal8ShortSky=summary(np,[r["enlarged"]["9-12"]["ratios"][2] for r in both]),
              nominal8FarSky=summary(np,[r["enlarged"]["12-16"]["ratios"][2] for r in both]))
    casu=dict(matched=sum("catalogue" in r for r in by_star.values()),clean=len(clean),
              radiusArcsec=radii.tolist(), apertureCorrectionsMag=aperture_corrections.tolist(),
              nightZpMinusImageMagZpt=delta_night,
              correctedRatiosHeader=[summary(np,[r["countRatioAtHeaderZp"][i] for r in clean]) for i in range(7)],
              correctedRatiosNight=[summary(np,[r["countRatioWithNightZp"][i] for r in clean]) for i in range(7)])
    report=dict(schema="BKL046_M8_VPHAS_CCD79_GAIA_XP_CASU_APERTURE_CONTROL_V1",pins=PINS,
                catalogueSha256=CATALOG_SHA,sameExposureBound=True,originalAperturesReproduced=23,
                publishedCasuCatalogue=casu, enlargedImageApertureRadiiArcsec=[4,6,8],
                analysedSkyAnnuli=wide, pairedAnnuli=pair, stars=by_star,
                exactSharedSpectralPsfQualified=False, absoluteDiffuseCalibrationAccepted=False,
                scientificClosures=0,nativeExecutions=0)
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
