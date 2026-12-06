"""Budget explicit MUSE cube and grid allocations at the recorded A826 geometries."""
from hashlib import sha256
import json
from math import prod
from pathlib import Path
import re
import sys
import tarfile

SOURCE="c74a958eb3c02b3e209dcecff63700db557d2f3fd186a64d9b3df4aa5054c658"
INGRESS="cc6a23ff6c61a7537096d33740487920ef7b4dba5f93d8483f2c80442ee50889"
HISTORIC="c2caec4efa2dd221b70891f1b3b0bd3e234b4c96b74d2f5f64e62d29a75a1b39"
MIB=1024**2
GIB=1024**3


def pinned(path,digest):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(f"{path.name}: pin differs")
    return raw


def member(bundle,name):
    f=bundle.extractfile("muse-2.8.7/muse/"+name)
    if f is None:
        raise ValueError(name)
    with f:
        return f.read().decode()


def main(root,out):
    log=pinned(root/"BKL046-30Dor-A826-origine-e-archivio-20261204/pipeline-A826.log",HISTORIC).decode()
    pattern=r"\[(MUSE\.[^]]+_pst)\.rblog\][^\n]*Output cube size (\d+) x (\d+) x (\d+) \(fit to data\)"
    sizes={r[0]:list(map(int,r[1:])) for r in re.findall(pattern,log)}
    assert len(sizes)==4
    ingress=json.loads(pinned(root/"BKL046-A826-payload-memoria-scipost-20261206/riscontro.json",INGRESS))
    p=root/"BKL046-30Dor-A826-scipost-ingressi-20261205/cpl-plugin-muse_2.8.7+dfsg.orig.tar.xz"
    pinned(p,SOURCE)
    with tarfile.open(p,"r:xz") as bundle:
        sampling=member(bundle,"muse_resampling.c")
        grid=member(bundle,"muse_pixgrid.c")
    begin=sampling.index("/* fill the cube for the data */")
    section=sampling[begin:sampling.index("muse_utils_memory_dump(",begin)]
    for marker in ("cpl_image_new(xsize, ysize, CPL_TYPE_FLOAT)",
                   "cpl_image_duplicate(image)", "cpl_image_new(xsize, ysize, CPL_TYPE_INT)",
                   "cpl_imagelist_set(cube->data, image, i)",
                   "cpl_imagelist_set(cube->stat, cpl_image_duplicate(image), i)",
                   "cpl_imagelist_set(cube->dq, image, i)"):
        assert marker in section
    assert "cpl_calloc(aSizeX * aSizeY * aSizeZ, sizeof(cpl_size))" in grid
    assert "aGrid->xmaps[aXIdx][iext].pix = cpl_malloc(2 * sizeof(cpl_size))" in grid
    assert "asel = cpl_table_where_selected(aPixtable->table)" in grid
    rows=[]
    for pose in ingress["poses"]:
        stage=pose["stage"]
        dims=sizes[stage]
        voxels=prod(dims)
        table=pose["fixedWidthColumnBytes"]
        assert table==28*pose["rows"]
        cube=voxels*12
        cases=[]
        for index_width in (4,8):
            grid_bytes=voxels*index_width
            aggregate=table+cube+grid_bytes
            cases.append(dict(indexBytes=index_width,mandatoryGridBytes=grid_bytes,
                              scenarioExplicitAllocatedPayloadBytes=aggregate,
                              scenarioExplicitAllocatedPayloadGiB=aggregate/GIB,
                              bytesAboveGuest7680MiB=aggregate-7680*MIB))
        rows.append(dict(stage=stage,historicalDimensions=dims,voxels=voxels,
                         stagedPixelTablePayloadBytes=table,threeCubePlanesBytes=cube,
                         assumedGridIndexScenarios=cases))
    report=dict(schema="BKL046_A826_RESAMPLING_ALLOCATION_SCENARIOS_V1",
                archiveLogSha256=HISTORIC,currentSourceSha256=SOURCE,currentInputReceiptSha256=INGRESS,
                historicalDimensionsAreMeasuredForLiveRun=False,guestBudgetMiB=7680,
                floatDataAndVarianceAndIntegerDqBytesPerVoxel=12,retainedEntireTableAssumption=True,
                includesOptionalSelectionAndGridOverflowAllocations=False,
                includesLibraryHeadersAllocatorAndGuestOverheads=False,
                measuredResidentMemory=False,scientificClosure=False,poses=rows)
    with out.open("x",encoding="utf-8",newline="\n") as f:
        f.write(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print(json.dumps([[(r["stage"],round(c["scenarioExplicitAllocatedPayloadGiB"],4))
                       for c in r["assumedGridIndexScenarios"]] for r in rows]))


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
