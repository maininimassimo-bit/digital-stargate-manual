"""Run aperture calibration on the valid mask of each individual exposure."""
import json
from pathlib import Path
import runpy
import sys
import warnings

from astropy.coordinates import SkyCoord
from astropy.wcs import FITSFixedWarning
import numpy as np


HERE=Path(__file__).resolve().parent
tools=runpy.run_path(str(HERE/"verifica.py"))
read=tools["read"]


def load_engines(root):
    paths=(
        ("BKL046-MARS-ZTF-epoche-controllo-20261206","misura-ripetibilita.py","e548a2d7d58295c5bf02068a7a38c5b3349bdaf19d2f116585d61aa088a71aaf"),
        ("BKL046-MARS-ZTF-epoche-riproduzione-pubblica-20261206","aperture.py","e3ca695769f26ec0a0fc5571611a52537a2c5497e34052d1b418dee2be02ecc9"),
        ("BKL046-MARS-ZTF-kernel-empirico-20261206","collauda-flusso.py","3e3bfb99473ad30aa86118fcaa3e6c8447e39518cbf49592b9f984657449362e"),
    )
    result=[]
    for folder,name,digest in paths:
        path=root/folder/name
        read(path,digest)
        result.append(runpy.run_path(str(path)))
    return result


def scene_pairs(root):
    directory=tools["FIRST"]
    source=directory/"verifica.py"
    read(source,"a52b7aa3ca805bc3f6079ea034c056b4ed64181804556d568925e86f4df3cf5b")
    first=runpy.run_path(str(source))
    centre=SkyCoord(*first["CENTRE"],unit="deg")
    initial=[first["epoch"](root,scene,centre)[0] for scene in first["SCENES"]]
    repeat=tools["REPEAT"]
    receipt=json.loads(read(repeat/"recupero-singolo.json",
                            "e0eb306a2c0c99c8cc48948732099915ee882b41f023552397b1cd1caaf2b89b"))
    later=[]
    for stamp in receipt["pair"]:
        paths={}
        hashes={}
        for product in receipt["accepted"]:
            if product["stamp"]!=stamp:
                continue
            [path]=repeat.glob("fits-*/"+product["file"])
            paths[product["role"]]=str(path)
            hashes[product["role"]]=product["sha256"]
        args=("",paths["sciimg"],hashes["sciimg"],paths["mskimg"],hashes["mskimg"])
        later.append(first["epoch"](root,args,centre)[0])
    return first,initial,later


def extract(scene,roster,fold,epoch,engines,ref_ids):
    core,aperture,shape=engines
    image,dq,wcs,_=scene
    valid={"train":[],"test":[]}
    variances=[row[epoch] for row in fold["kernelVariancesPixel2"]]
    for star in roster:
        ident=star["gaiaSource"]
        if ident not in ref_ids:
            continue
        tx,ty=wcs.world_to_pixel_values(star["ra"],star["dec"])
        centroid=core["centroid"](image,dq,np.asarray([tx,ty]))
        if centroid is None or np.linalg.norm(centroid[1]-[tx,ty])>2:
            continue
        patch=shape["cut"](image,dq,centroid[0],core["image_stamp"])
        if patch is None:
            continue
        raw,mask=patch
        fluxes=[]
        for variance in variances:
            image_patch=shape["filtered"](raw,variance)
            try:
                aperture_flux=aperture["paired_apertures"](image_patch,image_patch,mask,mask)["flux"]
            except aperture["PairDomainError"]:
                break
            fluxes.append({r:[record["referenceDn"]]*2 for r,record in aperture_flux.items()})
        if len(fluxes)!=len(variances):
            continue
        role="train" if sum(star["sector"])%2==fold["trainingGroup"] else "test"
        valid[role].append(dict(id=ident,fluxes=fluxes))
    return valid


def main(root):
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    cal=tools["ZP"]/"verifica.py"
    read(cal,"cc4ef8e69e18f450ab5bc0250305346f4a7e12782a57c3843dc45f483b08390b")
    photometry=runpy.run_path(str(cal))
    first,initial,later=scene_pairs(root)
    reference=initial[0][2]
    roster=first["roster"](root,reference)
    for row in roster:
        row["ra"],row["dec"]=reference.pixel_to_world_values(*row["peak"])
    refs,ps1_count=tools["ps1_catalog"](photometry,root,{row["gaiaSource"] for row in roster})
    header=photometry["zero_points"](root)
    baseline=json.loads(read(tools["FIRST"]/"riscontro.json",
        "b406d8bda37f35885b4a4b14f672d4d6e01678a54900d7592c1e7354098a5ee9"))["result"]
    followup=json.loads(read(tools["REPEAT"]/"riscontro.json",
        "a7cc466dcd951d6cb7d07d66be11367652d5ec371c73ba221a5878befbc435d3"))["result"]
    engines=load_engines(root)
    pairs=[]
    for pair,scenes in zip((baseline,followup),(initial,later),strict=True):
        records=[]
        for epoch,(stamp,scene) in enumerate(zip(pair["referenceIds"],scenes,strict=True)):
            folds=[]
            for fold in pair["comparison"]["folds"]:
                measured=extract(scene,roster,fold,epoch,engines,refs)
                evaluated,=tools["evaluate"]([dict(group=fold["trainingGroup"],**measured)],[stamp],refs,header)
                folds.append(evaluated)
            records.append(dict(stamp=stamp,folds=folds))
        pairs.append(records)
    return dict(schema="BKL046_TRIFID_PS1_INDIVIDUAL_EXPOSURE_APERTURE_CORRECTION_V1",pairs=pairs,
                ps1CatalogueRows=ps1_count,ps1Matched=len(refs),rosterCount=len(roster),
                sameKernelAsFrozenComparisons=True,usesJointNightMask=False,fitAndHoldoutMinimum=5,
                ps1RelativeCalibrationOnly=True,nativeExecutions=0,scientificClosure=False)


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True,allow_nan=False))
