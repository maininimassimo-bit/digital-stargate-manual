"""Audit how MUSE 2.8.7 could separate full reduction from a bounded OH cube."""
from decimal import Decimal
from hashlib import sha256
import json
from math import prod
from pathlib import Path
import sys
import tarfile
from xml.etree import ElementTree as ET

A826 = "BKL046-30Dor-A826-scipost-ingressi-20261205/"
GRID = "BKL046-30Dor-A826-finestra-combinazione-20261205/griglia-eso-verificata/"
SOURCES = {
    "source": (A826+"cpl-plugin-muse_2.8.7+dfsg.orig.tar.xz","c74a958eb3c02b3e209dcecff63700db557d2f3fd186a64d9b3df4aa5054c658"),
    "run": (A826+"ricetta-scipost.sh","816b6db40b6275b3e94ed5d3f8dd2f438c38fefd8946a76d7262a3c2b62347af"),
    "historical": ("BKL046-A826-scipost-default-storici-20261205/riscontro.json",
                   "946d9dad73440277544ed0f93b6c8d9cf153988446082e9aeca59cba8d5bacce"),
    "budget": ("BKL046-A826-scipost-griglia-memoria-20261206/riscontro.json",
               "31fd7bd969b5c601a8c25029dc446c79bcb3b317e0284ff01b814771c0e77b91"),
    "abi": ("BKL046-A826-scipost-ABI-griglia-20261206/riscontro.json",
            "bed21bd5adb97289a478510c90c97a60e04753ba47092046bdc4dccdeb1c91ba"),
    "grid": (GRID+"ricevuta-griglia.json","454b768f2c71cfc9832ba82785a6f90c87fc3fb19e4f8eb9187a3996557e9a02"),
}
GIB=1024**3


def checked(root,key):
    rel,pin=SOURCES[key]
    data=(root/rel).read_bytes()
    if sha256(data).hexdigest()!=pin:
        raise ValueError(f"{key}: fingerprint differs")
    return data


def order(lines,*anchors):
    positions=[next(i for i,s in enumerate(lines,1) if anchor in s) for anchor in anchors]
    if positions!=sorted(set(positions)):
        raise ValueError(f"Pipeline order differs: {anchors}")
    return dict(zip(anchors,positions,strict=True))


def main(root,output):
    for key in SOURCES:
        checked(root,key)
    with tarfile.open(root/SOURCES["source"][0]) as bundle:
        def source(relative):
            with bundle.extractfile("muse-2.8.7/"+relative) as file:
                return file.read().decode()
        scipost=source("recipes/muse_scipost.c")
        make_cube=source("recipes/muse_scipost_make_cube.c")
        post=source("muse/muse_postproc.c")
        resample=source("muse/muse_resampling.c")
        pixel=source("muse/muse_pixtable.c")
        xml=ET.fromstring(source("recipes/muse_scipost_make_cube.xml"))
        oldxml=ET.fromstring(source("recipes/muse_scipost.xml"))
    params={e.get("name"):e.findtext("default") for e in oldxml.iter("parameter")}
    assert params["autocalib"]=="none"
    spans={
        "scipost":order(scipost.splitlines(),"pixtables[i] = muse_postproc_process_exposure",
                        'if (strstr(aParams->save, "individual"))','muse_wcs_position_celestial(bigpixtable',
                        'if (strstr(aParams->save, "cube"))','if (strstr(aParams->save, "combined"))'),
        "postproc":order(post.splitlines(),"pt = muse_pixtable_load_merge_channels(exposure",
                         "muse_dar_correct(pt,","/* run self calibration","/* prepare sky (lines and)",
                         "The SKYMETHOD_NONE here reflects the subtract-model option"),
        "makeCube":order(make_cube.splitlines(),"muse_pixtable_load_restricted_wavelength(fn",
                         "if (wcstype == MUSE_PIXTABLE_WCS_NATSPH)",
                         "muse_postproc_cube_load_output_wcs(aProcessing)",
                         "muse_postproc_cube_resample_and_collapse(aProcessing"),
        "sizeOverride":order(resample.splitlines(),"muse_resampling_compute_size(aPixtable,",
                             "muse_resampling_override_size(&xsize","muse_resampling_override_wcs(cube",
                             "for (i = 0; i < zsize; i++)"),
    }
    assert "muse_pixtable *pt = muse_pixtable_load(aFilename);" in pixel
    assert {e.get("tag") for e in xml.iter("frame")} >= {"PIXTABLE_OBJECT","OUTPUT_WCS","DATACUBE_FINAL"}
    hist=json.loads(checked(root,"historical"))
    now=checked(root,"run").decode()
    assert "--skymethod=subtract-model --save=individual,stacked,cube,skymodel" in now
    assert hist["historicalParameters"]["lambdamin"]=="4000" and hist["historicalParameters"]["lambdamax"]=="10000"
    cube=json.loads(checked(root,"grid"))
    w=cube["wcs"]
    z,y,x=cube["shapeZYX"]
    spacing=Decimal(str(w["CD3_3"]))
    centers=[Decimal(str(w["CRVAL3"]))+(i+1-Decimal(str(w["CRPIX3"])))*spacing for i in range(z)]
    ids=cube["zeroBasedCorePlanes"]
    assert [float(centers[i]) for i in ids]==cube["airWavelengthCoreAngstrom"]
    assert (z,y,x)==(11,321,319) and w["CTYPE3"]=="AWAV"
    wcs=root / (GRID+"output-wcs.fits")
    wcs_pin=cube["products"]["output-wcs.fits"]["sha256"]
    if sha256(wcs.read_bytes()).hexdigest()!=wcs_pin:
        raise ValueError("Frozen ESO common grid differs")
    combo=(root/"BKL046-30Dor-A826-finestra-combinazione-20261205/prepara-ingressi-combinazione.py").read_bytes()
    combo_sha="12b9632615ac0586b52a81436042f4c7d99afadb13ffad99a40df56b78464fe8"
    assert sha256(combo).hexdigest()==combo_sha and b"lower,upper=core[0]-3.125,core[-1]+3.125" in combo
    stage=(root / (A826+"pacchetto-posa-01/stage.sof")).read_bytes()
    tags=[line.split()[-1] for line in stage.decode().splitlines() if line.strip()]
    assert tags.count("PIXTABLE_OBJECT")==24 and "OFFSET_LIST" not in tags
    function=post[post.index("muse_postproc_offsets_scale(muse_pixtable *aPT"):]
    assert "if (!aPT || !aOffsets) {" in function[:400]
    margin=Decimal("3.125")
    grid_bytes=json.loads(checked(root,"abi"))["compiledIndexBytes"]
    assert grid_bytes==8
    compact=(12+grid_bytes)*x*y*z
    historical=json.loads(checked(root,"budget"))["poses"]
    counts=[]
    for p in historical:
        full=(12+grid_bytes)*prod(p["historicalDimensions"])
        counts.append({"stage":p["stage"],"wholeCubeAndGridBytes":full,
                       "wholePayloadWithRetainedTableGiB":(full+p["stagedPixelTablePayloadBytes"])/GIB,
                       "windowCubeAndGridBytes":compact,"cubeGridAllocationReductionFactor":full/compact,
                       "inputTablePayloadStillPotentiallyLoadedGiB":p["stagedPixelTablePayloadBytes"]/GIB})
    report={
        "schema":"BKL046_A826_SPLIT_SCIPOST_WINDOW_ANALYSIS_V1","inputs":SOURCES,"lineOrder":spans,
        "proposedFullSpectrumReductionSave":["individual","skymodel"],
        "candidateCubeRecipe":"muse_scipost_make_cube","requiredInputSofTags":["PIXTABLE_OBJECT","OUTPUT_WCS"],
        "candidateCubeInput":"Spectrally cropped PIXTABLE_REDUCED in native coordinates, with no OFFSET_LIST",
        "explicitOffsetHandlingRequiredForOtherStages":True,
        "pose01SofSha256":sha256(stage).hexdigest(),"pose01HasNoOffsetList":True,
        "originalCombinationInput":"PIXTABLE_REDUCED native coordinates",
        "candidateSkyAndFluxStepsMustRemainFullSpectrum":True,
        "commonEsoWcsSha256":wcs_pin,"commonGridIsNotPerExposureFullGrid":True,
        "outputCentersAngstrom":[str(c) for c in centers],"coreIndices":ids,
        "existingCombinationCropSourceSha256":combo_sha,
        "existingCombinationInputAngstrom":[str(centers[ids[0]]-margin),str(centers[ids[-1]]+margin)],
        "proposedStandaloneInputAngstrom":[str(centers[0]-margin),str(centers[-1]+margin)],
        "proposalStillRequiresDirectInteriorCubeComparison":True,
        "budget":counts,"wholeTableLoadPrecedesRestriction":True,
        "globalPeakMemoryEstimated":False,"runSpeedMeasured":False,
        "candidateGuestExecuted":False,"scientificEquivalenceVerified":False}
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))