"""Calculate differential aperture residuals with FITS zero points and PS1 colours."""
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from astropy.io.fits import getheader
from astropy.time import Time
import numpy as np


HERE = Path(__file__).resolve().parent
OLD = HERE.parent/"BKL046-ZTF-Trifida-Fotometria-Centro-20261209"
REPEAT = HERE.parent/"BKL046-ZTF-Trifida-Ritagli-Estesi-20261209"
RECIPES = ("unconvolved","header","trainingMoments")


def sha(raw):
    return sha256(raw).hexdigest()


def read(path,digest):
    raw=path.read_bytes()
    if sha(raw)!=digest:
        raise ValueError(f"Frozen input differs: {path.name}")
    return raw


def selected_ids(pair):
    return {row["id"] for fold in pair["comparison"]["folds"] for row in fold["test"]}


def load_gaia(root, ids):
    source=root/"DSG-Shared-BKL046-M20-DECam-Gaia-registro-d5965b4af272"/"BKL046-M20-DECam-Gaia-registro-v1.zip"
    read(source,"d5965b4af272cfd04d9cffc1c79ce0eed26dacbd377bfba203ceefd99d3192dd")
    with ZipFile(source) as archive:
        raw=archive.read("catalog.csv")
    if sha(raw)!="cd8dc97c2e478235c1ec0b9b642ac1f9e6e923e77a89282d6490b29db2d85b8d":
        raise ValueError("Gaia catalogue differs")
    rows={r["source_id"]:r for r in csv.DictReader(StringIO(raw.decode("utf-8-sig"))) if r["source_id"] in ids}
    if set(rows)!=ids:
        raise ValueError("Gaia identities differ from the frozen holdout")
    return rows


def match_ps1(gaia):
    ps1=read(HERE/"ps1-dr2.csv","76ce2d3153f798fcb183ae43f60e70b155d1b40ada7ab25fa03e3df20b89070e")
    table=list(csv.DictReader(StringIO(ps1.decode("utf-8"))))
    if len(table)>=50000:
        raise ValueError("PS1 response is paginated")
    refs=np.asarray([[float(row[k]) for k in ("raMean","decMean","epochMean")] for row in table])
    epochs=Time(refs[:,2],format="mjd",scale="utc").jyear
    colours={}
    masked={}
    for id_,star in sorted(gaia.items()):
        ra,dec,ref_epoch=[float(star[key]) for key in ("ra","dec","ref_epoch")]
        dt=epochs-ref_epoch
        pm_ra,pm_dec=[float(star[key] or 0) for key in ("pmra","pmdec")]
        factor=np.cos(np.deg2rad(dec))
        x=3600*factor*(refs[:,0]-ra)-dt*pm_ra/1000
        y=3600*(refs[:,1]-dec)-dt*pm_dec/1000
        distance=np.hypot(x,y)
        matches=np.flatnonzero(distance<=1)
        if len(matches)!=1 or np.count_nonzero(distance<=2)!=1:
            masked[id_]="NO_UNIQUE_PS1_NEIGHBOUR"
            continue
        index=int(matches[0])
        row=table[index]
        g,r,eg,er=[float(row[key]) for key in ("gMeanPSFMag","rMeanPSFMag","gMeanPSFMagErr","rMeanPSFMagErr")]
        if (min(int(row["ng"]),int(row["nr"]))<3 or not 0<eg<.1 or not 0<er<.1
                or not (10<g<22 and 10<r<22 and -.5<g-r<3)):
            masked[id_]="PS1_COLOUR_QUALITY"
            continue
        colours[id_]=dict(ps1=row["objID"],offsetArcsec=float(distance[index]),gMinusR=g-r)
    if len({r["ps1"] for r in colours.values()})!=len(colours):
        raise ValueError("PS1 row has multiple Gaia counterparts")
    return colours,masked,len(table)


def zero_points(root):
    original=(root/"BKL046-M20-ZTF-Verifica-Identita-Celeste-20261209"/"1800-20250509-sci-retry.fits",
              root/"BKL046-M20-ZTF-Epoche-Indipendenti-20261209"/"retry-1200-20250606-sci.fits")
    az=("22f422163394bfe0241401211c9a53d873c148ff92299de1fe5b261db6671d33",
        "04e1ff223af3519567e1bdbd6ba029c2845c858289b8d21f29681c2a25150f92")
    manifest=json.loads(read(REPEAT/"recupero-singolo.json",
                             "e0eb306a2c0c99c8cc48948732099915ee882b41f023552397b1cd1caaf2b89b"))
    positions=list(zip(("20250509371586","20250606328808"),original,az,strict=True))
    for row in manifest["accepted"]:
        if row["role"]!="sciimg":
            continue
        candidates=list(REPEAT.glob("fits-*/"+row["file"]))
        if len(candidates)!=1:
            raise ValueError("Ambiguous FITS custody")
        positions.append((row["stamp"],candidates[0],row["sha256"]))
    values={}
    for stamp,file,digest in positions:
        read(file,digest)
        hdr=getheader(file)
        if "".join(hdr["PCOLOR"].lower().split())!="g-r" or stamp not in hdr["FILENAME"]:
            raise ValueError("Photometric colour definition or exposure differs")
        values[stamp]={"zero":float(hdr["MAGZP"]),"coefficient":float(hdr["CLRCOEFF"]),
                       "uncertainty":float(hdr["MAGZPUNC"]),"sha256":digest}
    return values


def compare(rows,zp_delta,colour_delta,colours):
    result={}
    keep=[row for row in rows if row["id"] in colours]
    for name,test,apply_colour in (("zeroPointAll",rows,False),("zeroPointMatched",keep,False),("zeroPointAndColour",keep,True)):
        recipes={}
        if len(test)>=5:
            for i,recipe in enumerate(RECIPES):
                out={}
                for radius in ("3","7"):
                    ratios=np.asarray([row["ratios"][i][radius] for row in test])
                    if not np.all(np.isfinite(ratios)&(ratios>0)):
                        raise ValueError("Invalid frozen flux ratio")
                    corrections=np.asarray([colour_delta*colours[row["id"]]["gMinusR"] for row in test]) if apply_colour else 0
                    residual=-2.5*np.log10(ratios)+zp_delta+corrections
                    out[radius]=dict(medianMag=float(np.median(residual)),
                                     p90AbsMag=float(np.quantile(np.abs(residual),.9)))
                recipes[recipe]=out
        result[name]=dict(count=len(test),recipes=recipes)
    return result


def main(root):
    pair1=json.loads(read(OLD/"riscontro.json","b406d8bda37f35885b4a4b14f672d4d6e01678a54900d7592c1e7354098a5ee9"))["result"]
    pair2=json.loads(read(REPEAT/"riscontro.json","a7cc466dcd951d6cb7d07d66be11367652d5ec371c73ba221a5878befbc435d3"))["result"]
    if {a["state"] for a in (pair1,pair2)}!={"COMPLETE"}:
        raise ValueError("The fixed input pairs are incomplete")
    ids=selected_ids(pair1)|selected_ids(pair2)
    colours,rejected,ps1_rows=match_ps1(load_gaia(root,ids))
    header=zero_points(root)
    originals=[]
    common=[]
    first,second=(pair1["comparison"]["folds"],pair2["comparison"]["folds"])
    for pair in (pair1,pair2):
        a,b=[header[k] for k in pair["referenceIds"]]
        z=b["zero"]-a["zero"]
        c=b["coefficient"]-a["coefficient"]
        originals.append(dict(nights=pair["referenceIds"],deltaZeroPoint=z,deltaColourCoefficient=c,
            folds=[dict(group=fold["trainingGroup"],**compare(fold["test"],z,c,colours)) for fold in pair["comparison"]["folds"]]))
    for before,after in zip(first,second,strict=True):
        shared={row["id"] for row in before["test"]}&{row["id"] for row in after["test"]}
        comparisons=[]
        omissions=[]
        for pair,fold in zip(originals,(before,after),strict=True):
            rows=[row for row in fold["test"] if row["id"] in shared]
            z,c=pair["deltaZeroPoint"],pair["deltaColourCoefficient"]
            comparisons.append(compare(rows,z,c,colours))
            matched=[row for row in rows if row["id"] in colours]
            changes={radius:[] for radius in ("3","7")}
            if len(matched)>=6:
                for left_out in matched:
                    sub=[row for row in matched if row["id"]!=left_out["id"]]
                    metrics=compare(sub,z,c,colours)["zeroPointAndColour"]["recipes"]
                    for radius in changes:
                        changes[radius].append(metrics["trainingMoments"][radius]["p90AbsMag"]-
                                               metrics["unconvolved"][radius]["p90AbsMag"])
            omissions.append({radius:dict(minimum=min(vals),maximum=max(vals),reductions=sum(v<0 for v in vals))
                              for radius,vals in changes.items() if vals})
        common.append(dict(group=before["trainingGroup"],count=len(shared),pairs=comparisons,leaveOneColourMatchOut=omissions))
    return dict(schema="BKL046_ZTF_TRIFID_HEADER_ZERO_POINT_COMPARISON_V1",headerByExposure=header,
        originalFolds=originals,commonFolds=common,colourMatches=colours,rejectedColourMatches=rejected,
        ps1Rows=ps1_rows,usesTrainingDerivedFluxScale=False,usesExternalApertureCorrection=False,
        absoluteFluxValidation=False,nativeExecutions=0,scientificClosure=False)


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True,allow_nan=False))
