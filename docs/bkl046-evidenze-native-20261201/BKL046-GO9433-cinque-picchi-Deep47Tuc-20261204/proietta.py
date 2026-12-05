"""Freeze projected positions before inspecting the independent mosaic pixels."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import warnings

HERE=Path(__file__).parent
BASE=HERE.parent
PAIRED=BASE/"BKL046-GO9433-coppie-saturazione-fisica-20261203"
DEEP=Path("O:/BKL046-ACS11677-DEEP47TUC-v1")
PINS={"prior":"239f3c5bf0c4350d5c95f6bf8019e578aedb8baca28ef29b642c3ea841532d11",
      "recurrence":"8f6bc14ce9415cc5989607aa2163752ac45b461f9bc24d6e29d7042575dee615",
      "shift":"b31cf18db15452b7d5d465915a11567ac016d7832028dc25a681847de672d78f"}

def checked(file,key):
    raw=file.read_bytes()
    if sha256(raw).hexdigest()!=PINS[key]:
        raise ValueError(f"Different pinned source: {key}")
    return raw

def main():
    report=Path(sys.argv[1])
    path=BASE/"BKL046-GO9433-compagne-note-controlli-20261204"/"verifica-estesa.py"
    assert checked(path,"prior")
    prior=runpy.run_path(str(path))
    rec=json.loads(checked(BASE/"BKL046-GO9433-ricorrenza-picchi-soglie-20261204"/"riscontro.json","recurrence"))
    select=[row for row in rec["unassociated"]["0.01"]["perStar"] if row["acrossVisitSkyPairs"]]
    if [row["source"] for row in select]!=[621,957,1011,1472,1563]:
        raise ValueError("Frozen population changed")
    raw=prior["read"](PAIRED/"verifica.py","parent")
    setup,boundary,_=raw.decode().partition("\nrows = []")
    if not boundary:
        raise ValueError("Pinned setup boundary absent")
    ns={"__name__":"fixed_engine","__file__":str(PAIRED/"verifica.py")}
    sys.argv=[ns["__file__"],str(BASE),str(PAIRED),"O:/BKL046-ACS-WFC-runtime-7.2.0"]
    exec(compile(setup,ns["__file__"],"exec"),ns)
    np,engine,p=ns["np"],ns["scope"],ns["p"]
    from astropy.io.fits import Header
    from astropy.wcs import WCS,FITSFixedWarning
    h=Header.fromstring(prior["read"](DEEP/"drz-primary-header.fits","mosaicHeader").decode("ascii"),sep="")
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore",category=FITSFixedWarning)
        mosaic=WCS(h)
    astrometry=json.loads(prior["read"](BASE/"BKL046-GO9433-picchi-HSC-astrometria-locale-20261204"/"riscontro-fit-locale.json","localAstrometry"))
    c=np.array([3600*np.cos(np.deg2rad(-72.07365)),3600])
    shift=np.asarray(astrometry["registration"]["visit01"]["translationArcsec"])/c
    translations=[]
    for name,origin,file in prior["REGIONS"]:
        fit=json.loads(prior["read"](file,name))["registration"]
        if not fit["qualified"] or fit["reflected"]:
            raise ValueError("Unqualified plate")
        z=complex(*origin)
        a=complex(*fit["complexSlope"])
        b=complex(*fit["intercept"])+z-a*z
        translations.append((a,b))
    a,b=[sum(k)/2 for k in zip(*translations)]
    f814=np.asarray(json.loads(checked(BASE/"BKL046-Deep47Tuc-controprova-F814W-20261204"/"riscontro-finale.json","shift"))["nativeShiftPixels"])
    reference=engine["read"](p["visits"]["visit01"][0],10)
    visit01={chip:record[2] for chip,record in reference.items()}
    del reference
    rows=[]
    for row in select:
        first=row["source"]
        ref=engine["sources"][first]
        wcs=visit01[ref["sourceExtension"]]
        primary=np.asarray(ref["first"])
        pair=row["nearestAcrossVisitSkyPair"]
        offsets=np.array([[0,0],pair["firstSkyGridOffset"],pair["secondSkyGridOffset"]])
        nominal=mosaic.all_world2pix(wcs.all_pix2world(primary+offsets,0)+shift,0)
        z=(nominal[:,0]+1j*nominal[:,1])*a+b
        pix=np.column_stack((z.real,z.imag))
        rows.append(dict(source=first,exposures=[pair["firstExposure"],pair["secondExposure"]],
                         f606w=pix.tolist(),f814w=(pix+f814).tolist()))
    data=dict(schema="BKL046_GO9433_FIVE_PEAK_MOSAIC_PROJECTIONS_V1",pins=PINS,rows=rows)
    with report.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(data,out,sort_keys=True,allow_nan=False,indent=2)
        out.write("\n")
    print(json.dumps(rows))

if __name__=="__main__":
    main()
