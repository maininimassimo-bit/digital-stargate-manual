"""Run the frozen M20 four-mask analysis on a disjoint bright/quiet pair."""
import csv
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import runpy
import sys
import warnings

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
DEST=Path(r"U:\coordinatore-r4-bkl046\BKL046-ZTF-M20-Coppia-Indipendente-20261207")
SCREEN="739ad1659a74394161fb6273eea3f2522b472601020ef5e5861ade5354eaeda5"
PARENT="a478cbda5e4f9af7ccb6062edd2633908f9af9b1469fb16c4ed3c44f78f66e1a"
BITS="a33e845981a989b28a185af176f8b1af909429099ac09dbdfadd6a35c173b6dc"
EXPECTED=("20180731263356","20180519439363")
CCDS=(8,12,14,15)
ROLES=("raw","mask","scienceCutout")


def need(ok,message):
    if not ok:
        raise ValueError(message)


def digest(value):
    return sha256(value).hexdigest()


def read(path,sha):
    value=path.read_bytes()
    need(digest(value)==sha,f"Pinned input changed: {path.name}")
    return value


def main(acquisition,manifest_sha,output,fits,WCS,np):
    frozen=read(acquisition,manifest_sha)
    data=json.loads(frozen)
    need(data["screenSha256"]==SCREEN,"Product acquisition lineage differs")
    selected=json.loads(read(HERE/"riscontro.json",SCREEN))["selected"]
    need((selected["bright"],selected["quiet"])==EXPECTED,"Exposure pair differs")
    rows=data["rows"]
    need([(row["ref"],row["ccd"],row["role"]) for row in rows]==
         [(ref,ccd,role) for ref in EXPECTED for ccd in CCDS for role in ROLES],"Product roster differs")
    products={(row["ref"],row["ccd"],row["role"]):row for row in rows}
    focal_pin="f970c877ef24518dc7ebeab328bf1cc05d1b8638a190567cba242ba362e09142"
    focal=read(HERE/"focal-20180519439363.csv",focal_pin)
    archived_ccds={int(row["ccdid"]) for row in csv.DictReader(focal.decode("utf-8-sig").splitlines())}
    need(14 not in archived_ccds,"Missing data disagrees with archive metadata")
    failed={(row["ref"],row["ccd"],row["role"]) for row in rows if row["status"]!="VERIFIED"}
    need(failed=={(EXPECTED[1],14,"mask"),(EXPECTED[1],14,"scienceCutout")},
         "Other missing products prevent running the independent-pair analysis")
    previous=BASE/"BKL046-ZTF-Raw-Rumore-DQ-20261207"/"misura.py"
    bit_module=BASE/"BKL046-ZTF-Raw-Rumore-DQ-Componenti-20261207"/"misura.py"
    read(previous,PARENT)
    read(bit_module,BITS)
    parent=runpy.run_path(str(previous))
    bits=runpy.run_path(str(bit_module))
    paths={}
    for label,(relative,expected_sha) in parent["PINS"].items():
        paths[label]=BASE/relative
        read(paths[label],expected_sha)
    raw,noise,wcs=[runpy.run_path(str(paths[key])) for key in ("rawLoader","noiseLoader","wcs")]
    raw["paths"]=lambda ref,ccd:DEST/products[(ref,ccd,"raw")]["file"]
    parent["setup"].__globals__["DATA"]=DEST
    reports=[]
    for ccd in CCDS:
        if ccd==14:
            reports.append(dict(ccd=ccd,qualified=False,reason="QUIET_SCIENCE_PRODUCTS_NOT_IN_IRSA_ROSTER",
                                focalPlaneMetadataSha256=focal_pin))
            continue
        prepared=[]
        for ref in EXPECTED:
            raw_record=products[(ref,ccd,"raw")]
            raw_file=DEST/raw_record["file"]
            content=read(raw_file,raw_record["sha256"])
            with fits.open(BytesIO(content),memmap=False) as ff:
                raw_pin=dict(raw_record,amplifier=ff[1].header["AMP_NAME"])
            mask=products[(ref,ccd,"mask")]
            cut=products[(ref,ccd,"scienceCutout")]
            pose=parent["setup"](mask,raw_pin,(DEST/cut["file"],cut["sha256"]),(raw,noise,wcs),fits,WCS,np)
            pose["dq"],_=parent["value_mask"](read(DEST/mask["file"],mask["sha256"]),ref,ccd,fits,np)
            prepared.append(pose)
        a,b=prepared
        record=dict(ccd=ccd,images=[a["identity"],b["identity"]])
        try:
            baseline=parent["supported_cells"](a,b,noise,np)
        except ValueError as exc:
            if not str(exc).startswith("Too few joint DQ cells"):
                raise
            reports.append(dict(record,qualified=False,reason=str(exc)))
            continue
        result=bits["assess"](a,b,parent,noise,baseline,np)
        reports.append(dict(record,qualified=True,support=baseline["support"],**result))
    result=dict(schema="BKL046_ZTF_M20_DISJOINT_PAIR_DQ_NOISE_V1",
                selectionSha256=SCREEN,acquisitionSha256=manifest_sha,previousMethodSha256=PARENT,
                bitMethodSha256=BITS,bright=EXPECTED[0],quiet=EXPECTED[1],comparisons=reports,
                sharesExposureWithPriorJune22Work=False,selectedUsingCalibratedLogSkyLevels=True,
                scientificClosures=0,nativeExecutions=0)
    with output.open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(result,writer,sort_keys=True,indent=2,allow_nan=False)
        writer.write("\n")


if __name__=="__main__":
    sys.path.insert(0,str(BASE/"BKL046-ACS-WFC-runtime-7.2.0"))
    import numpy as np
    import astropy
    from astropy.io import fits
    from astropy.wcs import FITSFixedWarning,WCS
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    need(np.__version__=="2.3.5" and astropy.__version__=="7.2.0","Scientific runtime differs")
    main(Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3]),fits,WCS,np)
