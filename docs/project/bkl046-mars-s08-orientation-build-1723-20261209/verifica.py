from hashlib import file_digest,sha256
import json
from pathlib import Path
from struct import unpack
import sys
from xml.etree import ElementTree as ET

import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS

TILE="258fe4a1f03f03cbd83b1b8da2d0a3657c9a5e4e082818d4e55d1e074bfe4688"
GRID="8887c57d451aeffede81b4babeb3d59383d13eb33d3ab56e38c95e90dd437a8d"
META="3a23f74b07ae9b2abe7e0eb4846771a5f8a6bd0dd5d101cae4bca1287ed45728"
PLAN="974d8d14180eb65727b6d55805b705a0383fc10d8f3587df2f887ec869dccb12"
SUBJECT="fbce844c1f50bee0805ffdd030840171926cdf7187f9b8df0b2cc9564d23059b"
BANDS={"B":73,"G":73,"Ha":72,"OIII":72,"R":73}
SIZES=(33,129,257)


def require(ok, label):
    if not ok:
        raise ValueError(label)


def checked(path, expected):
    raw=path.read_bytes()
    require(sha256(raw).hexdigest()==expected,f"PIN: {path.name}")
    return raw


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def read_catalog(path, reference):
    with path.open("rb") as stream:
        magic,length,reserved=unpack("<8sII",stream.read(16))
        require(magic==b"MARS0100" and reserved==0 and 0<length<4_194_304,"MARS header")
        raw=stream.read(length)
        require(sha256(raw).hexdigest()==META,"MARS metadata pin")
        stream.seek(0)
        require(file_digest(stream,"sha256").hexdigest()==reference["CATALOG_PIN"],"MARS archive pin")
    ns=reference["NS"]
    rows={group.attrib["filter"]:group.findall("m:Image",ns) for group in ET.fromstring(raw).findall("m:Group",ns)}
    require({key:len(value) for key,value in rows.items()}==BANDS,"MARS tile inventory")
    return {band:[(row.attrib["uuid"],reference["tile_geometry"](row)) for row in group] for band,group in rows.items()}


def cover(sky, geometry, grid_stats):
    coverage={}
    covered=[]
    for band, tiles in geometry.items():
        count=np.zeros(sky.size,dtype=np.int16)
        margin=np.full(sky.size,-np.inf)
        full=[]
        partial=0
        for uid,tile in tiles:
            mask,dist=grid_stats(sky,tile,np)
            count+=mask
            margin=np.maximum(margin,np.where(mask,dist,-np.inf))
            if mask.all():
                full.append(uid)
            elif mask.any():
                partial+=1
        included=count>0
        covered.append(included)
        coverage[band]=dict(covered=int(np.sum(included)),minimumMultiplicity=int(count.min()),
                            maximumMultiplicity=int(count.max()),wholeGridTiles=full,partialTiles=partial,
                            minimumBestMarginPx=float(margin.min()) if included.all() else None)
    return dict(bands=coverage,allBands=int(np.sum(np.logical_and.reduce(covered))))


def main(tile, grid, catalog, plan, subject, executable, output):
    ref={"__name__":"mars_tile_geometry"}
    integrator={"__name__":"mars_grid_geometry"}
    exec(compile(checked(tile,TILE),str(tile),"exec"),ref)
    exec(compile(checked(grid,GRID),str(grid),"exec"),integrator)
    descriptor=json.loads(checked(plan,PLAN))
    authority=json.loads(checked(subject,SUBJECT))
    require(authority["frozenInputsSha256"]==PLAN and authority["operation"]=="BKL046_MARS_ZTF_ORIENTATION_ONLY"
            and descriptor["operation"]=="BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC"
            and not descriptor["nativeLaunchAuthority"],
            "MARS subject binding")
    require(digest(executable)==authority["pixInsightSha256"],"PixInsight binary differs")
    geometry=read_catalog(catalog,ref)
    fields={}
    for name,row in descriptor["fields"].items():
        input_path=Path(row["inputFits"])
        reference=row["reference"]
        expected=reference["input"]
        require(input_path.stat().st_size==expected["byteLength"]
                and digest(input_path)==expected["sha256"]==row["inputFitsSha256"],f"{name} FITS pin")
        header=fits.getheader(input_path)
        width,height=header["NAXIS1"],header["NAXIS2"]
        require((width,height)==(reference["width"],reference["height"]),"FITS dimensions")
        wcs=WCS(header,naxis=2)
        anchors=np.asarray(reference["sentinels"])
        sky=wcs.pixel_to_world(anchors[:,0],anchors[:,1]).icrs
        expected_sky=SkyCoord(anchors[:,3],anchors[:,4],unit="deg")
        residual=float(sky.separation(expected_sky).arcsec.max())
        require(residual<=.001,f"{name} WCS sentinels")
        result=dict(sentinelMaxSeparationArcsec=residual,sentinelCoverage=cover(sky,geometry,integrator["grid_stats"]))
        grids={}
        for size in SIZES:
            xx,yy=np.meshgrid(np.linspace(-.5,width-.5,size),np.linspace(-.5,height-.5,size))
            sampled=wcs.pixel_to_world(xx.ravel(),yy.ravel()).icrs
            point=cover(sampled,geometry,integrator["grid_stats"])
            point["sampleCount"]=sampled.size
            point["declinationDeg"]=[float(sampled.dec.deg.min()),float(sampled.dec.deg.max())]
            grids[str(size)]=point
        fields[name]=dict(fitsSha256=expected["sha256"],grids=grids,**result)
    require(set(fields)=={"M20","Orion"},"Field roster")
    report=dict(schema="BKL046_MARS_S08_CANONICAL_ORIENTATION_GEOMETRY_V1",catalogSha256=ref["CATALOG_PIN"],
                metadataSha256=META,subjectSha256=SUBJECT,planSha256=PLAN,pixInsightSha256=authority["pixInsightSha256"],
                fields=fields,samplingOnly=True,atlasPixelsDecoded=False,nativeExecutions=0,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(report,writer,sort_keys=True,allow_nan=False,indent=2)
        writer.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))
