"""Recover the sky positions of the three recurring GO-9433 control peaks."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import warnings

BASE = Path(__file__).resolve().parent.parent
PAIRED = BASE/"BKL046-GO9433-coppie-saturazione-fisica-20261203"
DEEP = Path("O:/BKL046-ACS11677-DEEP47TUC-v1")
PINS = {
    "parent": "804149208b08aad11c69ceaa4141273c16dab5ef3b75b31c73eb4cc2f180dee8",
    "controls": "5b6579ea526fbe99085a9f0738ee7c0c69b9ee20844349390b7d3c48e9180f80",
    "mosaicHeader": "098cdd4cb10134690dd3f180012536dde71b02b2f501cf9bd4bc43818563f784",
    "localAstrometry": "a288d36efb9c8e8013a8a3e75df4e643c3bafd98413efa225211c3e08c1d797c",
}

def read(path, key):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != PINS[key]:
        raise ValueError(f"Pin differs: {key}")
    return raw

def main():
    report = Path(sys.argv[1])
    raw = read(PAIRED/"verifica.py", "parent")
    setup, boundary, _ = raw.decode().partition("\nrows = []")
    if not boundary:
        raise ValueError("Pinned setup boundary absent")
    ns = {"__name__":"fixed_engine", "__file__":str(PAIRED/"verifica.py")}
    sys.argv = [ns["__file__"], str(BASE), str(PAIRED), "O:/BKL046-ACS-WFC-runtime-7.2.0"]
    exec(compile(setup, ns["__file__"], "exec"), ns)
    np, engine, protocol = ns["np"], ns["scope"], ns["p"]
    from astropy.io.fits import Header
    from astropy.wcs import WCS, FITSFixedWarning
    rows = json.loads(read(BASE/"BKL046-GO9433-controlli-senza-compagno-20261204"/"riscontro-intervisita.json", "controls"))
    if rows["shortReferenceControls"] != 74 or {row["sourceOrdinal"] for row in rows["rows"]} != {567}:
        raise ValueError("Frozen screening case differs")
    reference = engine["sources"][567]
    astrometry=json.loads(read(BASE/"BKL046-GO9433-picchi-HSC-astrometria-locale-20261204"/"riscontro-fit-locale.json","localAstrometry"))
    # Apply the same coordinate convention as the frozen local HSC solution.
    scale = np.array([3600*np.cos(np.deg2rad(-72.07365)), 3600])
    visits = {}
    for visit, center, ext in (("visit01","first","sourceExtension"),("visit95","second","targetExtension")):
        data = engine["read"](protocol["visits"][visit][0],10)
        visits[visit]=(np.asarray(reference[center]), data[reference[ext]][2])
        del data
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", category=FITSFixedWarning)
        mosaic=WCS(Header.fromstring(read(DEEP/"drz-primary-header.fits","mosaicHeader").decode("ascii"),sep=""))
    peaks=[]
    for row in rows["rows"]:
        visit = row["visit"]
        anchor, wcs = visits[visit]
        [offset] = row["selectedPeakOffsetsShortGrid"]
        both = wcs.all_pix2world([anchor,anchor+offset],0)
        both += np.asarray(astrometry["registration"][visit]["translationArcsec"])/scale
        pixels = mosaic.all_world2pix(both,0)
        first, first_wcs = visits["visit01"]
        [first_offset] = row["selectedPeakOffsetsVisit01Grid"]
        common = first_wcs.all_pix2world([first+first_offset],0)
        common += np.asarray(astrometry["registration"]["visit01"]["translationArcsec"])/scale
        pixels_common = mosaic.all_world2pix(common,0)[0]
        peaks.append(dict(visit=visit, exposure=row["exposure"], primarySkyDegrees=both[0].tolist(),
                          peakCommonNominalMosaicPixel=pixels_common.tolist(),
                          peakSkyDegrees=both[1].tolist(), primaryNominalMosaicPixel=pixels[0].tolist(),
                          peakNominalMosaicPixel=pixels[1].tolist()))
    data01=engine["read"](protocol["visits"]["visit01"][0],10)
    anchors=[]
    for chip,(_,_,wcs,_,_) in data01.items():
        subset=[(i,r["first"]) for i,r in enumerate(engine["sources"])
                if i!=567 and r["sourceExtension"]==chip and not(r["firstCoreFlags"]|r["secondCoreFlags"])
                and min(r["firstPeakAboveSky"],r["secondPeakAboveSky"])>=400.]
        if not subset:
            continue
        sky=wcs.all_pix2world([point for _,point in subset],0)
        sky+=np.asarray(astrometry["registration"]["visit01"]["translationArcsec"])/scale
        pixels=mosaic.all_world2pix(sky,0)
        anchors.extend([i,point.tolist()] for (i,_),point in zip(subset,pixels,strict=True) if np.isfinite(point).all())
    data=dict(schema="BKL046_GO9433_CONTROL_567_ASTROMETRY_V2", pins=PINS, peaks=peaks, unrelatedAnchors=anchors)
    with report.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(data,out,sort_keys=True,allow_nan=False,indent=2)
        out.write("\n")
    print(json.dumps(peaks))

if __name__=="__main__":
    main()
