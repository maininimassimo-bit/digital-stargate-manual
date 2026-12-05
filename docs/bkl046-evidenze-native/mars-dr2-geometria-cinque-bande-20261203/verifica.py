"""Read the pinned MARS catalogue geometry in all five bands without decoding pixels."""
from hashlib import file_digest,sha256
import json
from pathlib import Path
from struct import unpack
import sys
from xml.etree import ElementTree as ET

CHECKER = "258fe4a1f03f03cbd83b1b8da2d0a3657c9a5e4e082818d4e55d1e074bfe4688"
METADATA = "3a23f74b07ae9b2abe7e0eb4846771a5f8a6bd0dd5d101cae4bca1287ed45728"
BANDS = {"B":73,"G":73,"Ha":72,"OIII":72,"R":73}
SIDE = 129


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def grid_stats(sky, geometry, np):
    wcs,start,matrix,dims = geometry
    points = np.column_stack(wcs.world_to_pixel(sky))@np.linalg.inv(matrix).T+start
    finite=np.isfinite(points).all(axis=1)
    margin=np.minimum(points,dims-points).min(axis=1)
    mask=finite & (points>=0).all(axis=1) & (points<dims).all(axis=1)
    return mask,margin


def main(checker, catalog, deps, out):
    sys.path.insert(0,str(deps))
    raw=checker.read_bytes()
    require(sha256(raw).hexdigest()==CHECKER,"PRIOR_CHECKER_PIN")
    scope={"__name__":"mars_catalog_checker"}
    exec(compile(raw,str(checker),"exec"),scope)
    np, WCS, fits = (scope[k] for k in ("np","WCS","fits"))
    with catalog.open("rb") as stream:
        magic,length,reserved=unpack("<8sII",stream.read(16))
        require(magic==b"MARS0100" and reserved==0 and 0<length<4_194_304,"HEADER")
        metadata=stream.read(length)
        require(sha256(metadata).hexdigest()==METADATA,"METADATA_PIN")
        stream.seek(0)
        require(file_digest(stream,"sha256").hexdigest()==scope["CATALOG_PIN"],"ARCHIVE_PIN")
    ns=scope["NS"]
    records={group.attrib["filter"]:group.findall("m:Image",ns) for group in
             ET.fromstring(metadata).findall("m:Group",ns)}
    require({name:len(rows) for name,rows in records.items()}==BANDS,"FILTER_SCOPE")
    geometry={band:[(r.attrib["uuid"],scope["tile_geometry"](r)) for r in band_records]
              for band,band_records in records.items()}
    pilots={}
    for name,(path,pin) in scope["PILOTS"].items():
        file=Path(path)
        require(digest(file)==pin,"PILOT_PIN:"+name)
        header=fits.getheader(file)
        height,width=header["NAXIS2"],header["NAXIS1"]
        x,y=np.meshgrid(np.linspace(-.5,width-.5,SIDE),np.linspace(-.5,height-.5,SIDE))
        sky=WCS(header,naxis=2).pixel_to_world(x.ravel(),y.ravel()).icrs
        counts={}
        bands={}
        for band,tiles in geometry.items():
            n=np.zeros(len(sky),dtype=np.int16)
            band_full=[]
            partial=0
            combined_margin=np.full(len(sky),-np.inf)
            for uid,tile in tiles:
                mask,margin=grid_stats(sky,tile,np)
                n+=mask
                partial+=bool(mask.any() and not mask.all())
                combined_margin=np.maximum(combined_margin,np.where(mask,margin,-np.inf))
                if mask.all():
                    band_full.append({"tile":uid,"minimumEdgeMarginTilePx":float(margin.min())})
            counts[band]=n
            bands[band]={"coveredGridPoints":int((n>0).sum()),"minMultiplicity":int(n.min()),
                         "maxMultiplicity":int(n.max()),"partialTiles":partial,
                         "fullTiles":band_full,
                         "minBestMarginTilePx":float(combined_margin.min()) if (n>0).all() else None}
        prior=scope["pilot"](path,pin)
        prior_red=[grid_stats(prior,tile,np)[0] for _,tile in geometry["R"]]
        expected=1089 if name=="IC1805" else 0
        require(int(np.logical_or.reduce(prior_red).sum())==expected,"ORIGINAL_GRID_NOT_REPRODUCED")
        pilots[name]={"fitsSha256":pin,"width":width,"height":height,"bands":bands,
                      "allFiveBandIntersection":int(np.logical_and.reduce([n>0 for n in counts.values()]).sum()),
                      "originalRedGridReproduced":True}
    result={"schema":"BKL046_MARS_DR2_GEOMETRIC_ALL_FILTERS_V1","catalogSha256":scope["CATALOG_PIN"],
            "catalogueMetadataSha256":METADATA,"gridSide":SIDE,"gridSamples":SIDE**2,"pilots":pilots,
            "projection":"linear tile TAN metadata, no distortion fit",
            "decodedAtlasPixels":False,"nativeExecutions":0,"scientificClosures":0}
    with out.open("x", encoding="utf-8",newline="\n") as stream:
        json.dump(result,stream,sort_keys=True,indent=2,allow_nan=False)
        stream.write("\n")


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
