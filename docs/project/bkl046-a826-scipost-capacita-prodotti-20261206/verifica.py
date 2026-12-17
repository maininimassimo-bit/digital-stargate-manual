"""Stress the A826 archive capacity against the source-backed product layout."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import tarfile

SOURCE="c74a958eb3c02b3e209dcecff63700db557d2f3fd186a64d9b3df4aa5054c658"
RECIPE="816b6db40b6275b3e94ed5d3f8dd2f438c38fefd8946a76d7262a3c2b62347af"
INGRESS="cc6a23ff6c61a7537096d33740487920ef7b4dba5f93d8483f2c80442ee50889"
HISTORIC="c2caec4efa2dd221b70891f1b3b0bd3e234b4c96b74d2f5f64e62d29a75a1b39"
DELIVERY="96411bf14f2032cc6ebef9266b7444b5987d50cedabce698e142a891afcd80b4"
GIB=1024**3


def pinned(path,digest):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(f"{path.name}: pin differs")
    return raw


def member(bundle,name):
    f=bundle.extractfile("muse-2.8.7/"+name)
    if f is None:
        raise ValueError(name)
    with f:
        return f.read().decode()


def main(root,out):
    base=root/"BKL046-30Dor-A826-scipost-ingressi-20261205"
    recipe=pinned(base/"ricetta-scipost.sh",RECIPE).decode()
    assert "--skymethod=subtract-model --save=individual,stacked,cube,skymodel --format=sdpCube" in recipe
    assert "--autocalib=" not in recipe
    assert 'test "$capacity" -eq 34359738368' in recipe and '-eq 42949672960' in recipe
    path=base/"cpl-plugin-muse_2.8.7+dfsg.orig.tar.xz"
    pinned(path,SOURCE)
    with tarfile.open(path,"r:xz") as bundle:
        scipost=member(bundle,"recipes/muse_scipost.c")
        defaults=member(bundle,"recipes/muse_scipost_z.c")
        post=member(bundle,"muse/muse_postproc.c")
        pix=member(bundle,"muse/muse_pixtable.c")
        resampling=member(bundle,"muse/muse_resampling.c")
    assert re.search(r"MUSE_SCIPOST_PARAM_SKYMETHOD_SUBTRACT_MODEL,\s+MUSE_POSTPROC_SKYMETHOD_NONE",scipost)
    assert re.search(r'cpl_parameter_new_enum\("muse\.muse_scipost\.autocalib",.{0,700}?\(const char \*\)"none"',
                     defaults,re.S)
    guard=post[post.index("/* prepare sky (lines and) continuum"):post.index("/* Create white light image and sky mask, if still needed */")]
    assert "MUSE_POSTPROC_SKYMETHOD_MODEL" in guard and "MUSE_POSTPROC_SKYMETHOD_SIMPLE" in guard
    assert "MUSE_POSTPROC_SKYMETHOD_NONE" not in guard and "muse_pixtable_duplicate(pt)" in guard
    assert "muse_sky_subtract_continuum(pt, aProp->sky_continuum)" in post
    assert "muse_sky_subtract_lines(pt, aProp->sky_lines, aProp->lsf_cube)" in post
    assert 'cpl_table_duplicate_column(aPixtable->table, "ifuslice"' in pix
    assert "cpl_table_wrap_int(slice_pixtable->table, cdata + i_row, cname)" in pix
    assert "cpl_table_wrap_float(slice_pixtable->table, cdata + i_row, cname)" in pix
    image=resampling[resampling.index("muse_resampling_image_weighted(muse_image"):resampling.index(
        "} /* muse_resampling_image_weighted() */")]
    assert "aImage->data = cpl_image_new" in image and "CPL_TYPE_FLOAT" in image
    assert "aImage->stat = " not in image and "aImage->dq = " not in image
    assert "muse_cplimage_concat_x(image->data, slice->data)" in resampling
    log=pinned(root/"BKL046-30Dor-A826-origine-e-archivio-20261204/pipeline-A826.log",HISTORIC).decode()
    historical=re.findall(r"\[MUSE\.2014-08-19T09:10:05\.503_pst\.rblog\][^\n]*Created product (\S+)",log)
    assert sorted(historical)==["DATACUBE_FINAL.fits","IMAGE_FOV_0001.fits",
                                "OBJECT_RESAMPLED.fits","PIXTABLE_REDUCED_0001.fits"]
    assert re.search(r"09:10:05\.503_pst\.rblog[^\n]*Output cube size 319 x 309 x 3801",log)
    assert re.search(r"09:10:05\.503_pst\.rblog[^\n]*sky subtraction of 1152 slices",log)
    v=json.loads(pinned(root/"BKL046-A826-payload-memoria-scipost-20261206/riscontro.json",INGRESS))["poses"][0]
    assert v["stage"]=="MUSE.2014-08-19T09:10:05.503_pst"
    array=v["fixedWidthColumnBytes"]
    inputs=json.loads(pinned(base/"pacchetto-posa-01/consegna.json",DELIVERY))["transfer"]["bytes"]
    dims=(319,309,3801)
    n_slices=1152
    cube_allowance=dims[0]*dims[1]*dims[2]*12
    fov_allowance=dims[0]*dims[1]*12
    reserve=GIB
    stable_output=array+cube_allowance+fov_allowance
    width_cost=4*dims[2]
    output_limit=(32*GIB-reserve-stable_output)//width_cost
    scratch_limit=(40*GIB-reserve-inputs-stable_output)//width_cost
    cases=[]
    for width in (50,100,200):
        stacked=n_slices*width*width_cost
        saved=stable_output+reserve+stacked
        cases.append(dict(assumedMeanSliceWidth=width,stackedWidth=n_slices*width,
                          stackedDataBytes=stacked,estimatedArchiveQuotaBytes=saved,
                          estimatedScratchQuotaBytes=saved+inputs))
    report=dict(schema="BKL046_A826_SCIPOST_OUTPUT_CAPACITY_SCENARIOS_V1",historicalLogSha256=HISTORIC,
                recipeSha256=RECIPE,sourceSha256=SOURCE,deliverySha256=DELIVERY,historicalDimensions=dims,
                historicalOutputNames=historical,tableFixedWidthBytes=array,
                assumedCubeDataPlanes=3,assumedBytesPerCubePixel=4,modelledCubeBytes=cube_allowance,
                modelledFovBytes=fov_allowance,stackedSciencePlaneCount=1,stackedWavelengthBinsAssumed=dims[2],
                scratchInputTransferAllowanceBytes=inputs,reserveBytesPerBudget=reserve,
                archiveCapacityBytes=32*GIB,scratchCapacityBytes=40*GIB,
                archiveMaxStackedWidthColumnsUnderAssumptions=output_limit,
                scratchMaxStackedWidthColumnsUnderAssumptions=scratch_limit,
                meanSliceWidthAtLimitingBudget=min(output_limit,scratch_limit)/n_slices,
                caseEstimates=cases,skyModelRefitSelected=False,fullColumnCopyForSlices=False,
                temporarySliceIndexColumnBytesIfAllRowsRetained=4*v["rows"],
                currentRunOutputSizesMeasured=False,scientificClosure=False)
    with out.open("x",encoding="utf-8",newline="\n") as f:
        f.write(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print(json.dumps({key:report[key] for key in ("meanSliceWidthAtLimitingBudget","caseEstimates",
                    "temporarySliceIndexColumnBytesIfAllRowsRetained")}))


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
