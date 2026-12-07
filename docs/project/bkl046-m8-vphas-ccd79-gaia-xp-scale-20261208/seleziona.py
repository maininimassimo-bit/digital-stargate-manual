"""Freeze an aperture-screened Gaia XP roster on the same VPHAS detector."""
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import runpy
import sys

ROOT=Path("O:/")
HERE=Path(__file__).parent
PARENT=ROOT/"BKL046-M8-MUSE-VPHAS-Stelle-20261208/verifica-stelle.py"
PARENT_SHA="56c5edf0dd5c611534f49daf14d5d9737b60e12ce7f601947bc47f6a96fda3cd"
TAP="d17af5360fddf00509031091990ac0dda2ddebff8416691f0c98fbe37d163ea7"


def need(condition,reason):
    if not condition:
        raise ValueError(reason)


def main(raw_dir,output):
    need(sha256(PARENT.read_bytes()).hexdigest()==PARENT_SHA,"APERTURE_DRIVER")
    lib=runpy.run_path(str(PARENT))
    np,fits,WCS,SkyCoord=(lib[x] for x in ("np","fits","WCS","SkyCoord"))
    expected=json.loads(lib["pinned"]("BKL046-M8-Pesi-Pixel-20261207/ingressi.json"))
    for name in ("ha-sci.fz","ha-conf.fz"):
        lib["verify"](raw_dir/name,expected[name]["sha256"])
    xp=(HERE/"xp.csv").read_bytes()
    need(sha256(xp).hexdigest()==TAP,"TAP_PIN")
    availability={r["source_id"]:r["phot_variable_flag"] for r in csv.DictReader(StringIO(xp.decode("ascii")))}
    catalog=list(csv.DictReader(StringIO(lib["pinned"](
        "BKL046-M8-ZTF-Gaia-Copertura-20261207/gaia.csv").decode("ascii"))))
    positions=SkyCoord([float(r["ra"]) for r in catalog],[float(r["dec"]) for r in catalog],unit="deg")
    candidates=[i for i,row in enumerate(catalog) if row["source_id"] in availability
                and availability[row["source_id"]]!="VARIABLE" and row["pmra"] and row["pmdec"]]
    anchors=[catalog[i] for i in candidates]
    with fits.open(raw_dir/"ha-sci.fz") as science, fits.open(raw_dir/"ha-conf.fz") as confidence:
        h=science[23].header
        need(science[23].name=="ESO_CCD_#79","CCD")
        date=science[0].header["DATE-OBS"]
        dt=(science[0].header["MJD-OBS"]-(2457388.5-2400000.5))/365.25/3600000
        sky=positions[candidates].spherical_offsets_by(
            np.array([float(r["pmra"]) for r in anchors])*dt*lib["units"].deg,
            np.array([float(r["pmdec"]) for r in anchors])*dt*lib["units"].deg)
        wcs=WCS(h).celestial
        scale=float(np.sqrt(abs(np.linalg.det(wcs.pixel_scale_matrix))))*3600
        x,y=wcs.world_to_pixel(sky)
        a=science[23].data
        c=confidence[science[23].name].data>=90
        inside=(x>=0)&(y>=0)&(x<a.shape[1])&(y<a.shape[0])
        outcomes=[]
        for i in np.flatnonzero(inside):
            if np.count_nonzero(positions[candidates[i]].separation(positions).arcsec<8.)!=1:
                continue
            result,reason=lib["aperture"](a,c,(x[i],y[i]),scale,40000)
            row=anchors[i]
            outcomes.append(dict(id=row["source_id"],g=float(row["phot_g_mean_mag"]),
                                 ra=float(sky[i].ra.deg),dec=float(sky[i].dec.deg),reason=reason,
                                 accepted=not reason and .9<=result["growth3to4"]<=1.1,
                                 photometry=result))
    kept=[r for r in outcomes if r["accepted"]]
    chosen=sorted(kept,key=lambda r:(r["dec"],int(r["id"])))
    if len(chosen)>30:
        chosen=[chosen[i] for i in np.rint(np.linspace(0,len(chosen)-1,30)).astype(int)]
    report=dict(schema="BKL046_M8_CCD79_GAIA_XP_APERTURE_ROSTER_V1",dateObs=date,ccd=79,
                parentDriverSha256=PARENT_SHA,tapResultSha256=TAP,sourceList=outcomes,
                availableTapRows=len(availability),eligible=len(kept),selectedIds=[r["id"] for r in chosen],
                selectionIndependentOfSpectralResponse=True)
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
