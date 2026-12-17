"""Read the pinned MARS catalogue geometry in all five bands without decoding pixels."""
from hashlib import file_digest,sha256
import json
from io import BytesIO
from zipfile import ZipFile
from pathlib import Path
from struct import unpack
import sys
from xml.etree import ElementTree as ET

CHECKER = "258fe4a1f03f03cbd83b1b8da2d0a3657c9a5e4e082818d4e55d1e074bfe4688"
METADATA = "3a23f74b07ae9b2abe7e0eb4846771a5f8a6bd0dd5d101cae4bca1287ed45728"
BANDS = {"B":73,"G":73,"Ha":72,"OIII":72,"R":73}
SIDE = 129
DESCRIPTOR = "87de96a7244cae86df004de20f01e372c4c9ccc5421d292d11b8cec9c3fe5b32"
INPUT_ZIP = "ecca8acbcc83abbf9edc4ddbba4f1d0d4ce7ac37e36c7bdc40adb2231fe9e971"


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


def main(checker, catalog, descriptor, archive, deps, out):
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
    desc_raw=descriptor.read_bytes()
    require(sha256(desc_raw).hexdigest()==DESCRIPTOR,"DECAM_DESCRIPTOR_PIN")
    desc=json.loads(desc_raw)
    require(desc["fieldsInOrder"]==["Orion","M20"] and
            desc["runtime"]["MARS"]=={"byteLength":catalog.stat().st_size,"sha256":scope["CATALOG_PIN"]},
            "DECAM_DESCRIPTOR_SCOPE")
    require(digest(archive)==INPUT_ZIP,"DECAM_ARCHIVE")
    names={r["label"]:r for r in desc["members"] if r["label"] in ("Orion","M20")}
    require(set(names)=={"Orion","M20"},"DECAM_MEMBERS")
    pilots={}
    for name in desc["fieldsInOrder"]:
        info=names[name]
        require(info["archive"]==archive.name,"DECAM_ARCHIVE_NAME")
        pin=info["sha256"]
        with ZipFile(archive) as source:
            require(source.namelist().count(info["name"])==1,"DECAM_MEMBER_NAME")
            fits_bytes=source.read(info["name"])
        require(sha256(fits_bytes).hexdigest()==pin,"DECAM_FITS_PIN:"+name)
        with fits.open(BytesIO(fits_bytes),memmap=False) as hdus:
            header=hdus[0].header
            require(hdus[0].verify_checksum()==1 and hdus[0].verify_datasum()==1,"DECAM_FITS_CHECKSUM")
        require(header["NAXIS1"]==2046 and header["NAXIS2"]==4094 and
                header["EXPTIME"]==150 and header["CTYPE1"]=="RA---TPV" and
                header["CTYPE2"]=="DEC--TPV","DECAM_FITS_GEOMETRY")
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
        px,py=np.meshgrid(np.linspace(-.5,width-.5,33),np.linspace(-.5,height-.5,33))
        prior=WCS(header,naxis=2).pixel_to_world(px.ravel(),py.ravel()).icrs
        prior_red=[grid_stats(prior,tile,np)[0] for _,tile in geometry["R"]]
        expected=1089 if name=="Orion" else 0
        require(int(np.logical_or.reduce(prior_red).sum())==expected,"ORIGINAL_GRID_NOT_REPRODUCED")
        pilots[name]={"fitsSha256":pin,"width":width,"height":height,"bands":bands,
                      "allFiveBandIntersection":int(np.logical_and.reduce([n>0 for n in counts.values()]).sum()),
                      "fitsChecksumVerified":True,"sampledRedExpectationPreserved":True}
    result={"schema":"BKL046_MARS_DR2_DECAM_DESCRIPTOR_GEOMETRY_V1","catalogSha256":scope["CATALOG_PIN"],
            "descriptorSha256":DESCRIPTOR,"inputZipSha256":INPUT_ZIP,"fieldsInOrder":desc["fieldsInOrder"],
            "catalogueMetadataSha256":METADATA,"gridSide":SIDE,"gridSamples":SIDE**2,"pilots":pilots,
            "projection":"linear tile TAN metadata, no distortion fit",
            "decodedAtlasPixels":False,"nativeExecutions":0,"scientificClosures":0}
    with out.open("x", encoding="utf-8",newline="\n") as stream:
        json.dump(result,stream,sort_keys=True,indent=2,allow_nan=False)
        stream.write("\n")


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
