import base64
import hashlib
import json
from pathlib import Path
import struct
import sys
import xml.etree.ElementTree as ET


PLAN="51a346d4322520a77f3a1b817d71077914f68610396d025af1c7590fc68a6b34"
KNOWN="92b9971487e58887e23260cbdD51ebe20ad7ed283d98c831d0f404bc7e1347fe".lower()
HEADER="3a23f74b07ae9b2abe7e0eb4846771a5f8a6bd0dd5d101cae4bca1287ed45728"


def sha_file(file):
    with file.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def read(path,pin):
    if sha_file(path)!=pin:
        raise ValueError(f"Different source {path.name}")
    return path.read_bytes()


def main():
    directory,archive,dependencies=map(Path,sys.argv[1:])
    sys.path.insert(0,str(dependencies))
    import numpy as np
    from astropy import units as u
    from astropy.io import fits
    from astropy.wcs import WCS

    previous=archive/"BKL046-MARS-DR2-DECam-descrittore-geometria-20261203"/"riscontro.json"
    baseline=json.loads(read(previous,KNOWN))
    plan_path=archive/"BKL046-MARS-DECam-ingressi-piano-20261203"/"piano-candidato.json"
    plan=json.loads(read(plan_path,PLAN))
    atlas=Path(plan["mars"]["path"])
    if atlas.stat().st_size!=plan["mars"]["byteLength"] or sha_file(atlas)!=plan["mars"]["sha256"]:
        raise ValueError("MARS file does not match the candidate")
    with atlas.open("rb") as file:
        magic,size,reserved=struct.unpack("<8sII",file.read(16))
        if magic!=b"MARS0100" or reserved or not 0<size<4194304:
            raise ValueError("Invalid MARS framing")
        data=file.read(size)
    if hashlib.sha256(data).hexdigest()!=HEADER:
        raise ValueError("MARS metadata differs")
    xml=ET.fromstring(data)
    ns={"m":"http://www.pixinsight.com/xmars"}
    catalog={}
    for group in xml.findall("m:Group",ns):
        tiles=[]
        for tile_number,tile in enumerate(group.findall("m:Image",ns)):
            properties={p.attrib["id"].split(":")[-1]:p.text
                        for p in tile.findall("m:AstrometricSolution/m:Property",ns)}
            if properties["ProjectionSystem"]!="Gnomonic":
                raise ValueError("Expected TAN projection")
            def vector(key,count):
                return np.array(struct.unpack("<"+"d"*count,base64.b64decode(properties[key],validate=True)))
            sky=vector("ReferenceCelestialCoordinates",2)
            offset=vector("ReferenceImageCoordinates",2)
            matrix=vector("LinearTransformationMatrix",4).reshape(2,2)
            wcs=WCS(naxis=2)
            wcs.wcs.ctype=["RA---TAN","DEC--TAN"]
            wcs.wcs.crval=sky
            wcs.wcs.crpix=[1,1]
            wcs.wcs.cdelt=[1,1]
            wcs.wcs.radesys="ICRS"
            tiles.append((tile_number,tile.attrib["uuid"],wcs,np.linalg.inv(matrix),offset,
                          np.array([int(tile.attrib["width"]),int(tile.attrib["height"])])))
        catalog[group.attrib["filter"]]=tiles
    if {b:len(tiles) for b,tiles in catalog.items()}!={"B":73,"G":73,"Ha":72,"OIII":72,"R":73}:
        raise ValueError("Unexpected band inventory")
    scenarios=[(0,0)]+[(r,a) for r in (60,180,300) for a in range(0,360,45)]
    rows=[]
    for field in plan["fieldOrder"]:
        info=plan["fields"][field]["fits"]
        file=Path(info["path"])
        if file.stat().st_size!=info["byteLength"] or sha_file(file)!=info["sha256"]:
            raise ValueError("DECam pilot differs")
        with fits.open(file,memmap=False) as doc:
            header=doc[0].header
        width,height=header["NAXIS1"],header["NAXIS2"]
        x,y=np.meshgrid(np.linspace(-.5,width-.5,33),np.linspace(-.5,height-.5,33))
        nominal=WCS(header,naxis=2).pixel_to_world(x.ravel(),y.ravel()).icrs
        sky=[nominal.directional_offset_by(a*u.deg,r*u.arcsec) if r else nominal for r,a in scenarios]
        ra=np.concatenate([s.ra.deg for s in sky])
        dec=np.concatenate([s.dec.deg for s in sky])
        covered={}
        footprints={}
        single_tile_loss={}
        redundant={}
        margins={}
        for band,tiles in catalog.items():
            overlap=np.zeros(ra.size,dtype=np.int16)
            best=np.full(ra.size,-np.inf)
            covering_tile=np.full(ra.size,-1,dtype=np.int16)
            footprints[band]=[{} for _ in scenarios]
            for tile_number,tile_id,wcs,inverse,offset,dims in tiles:
                gx,gy=wcs.all_world2pix(ra,dec,0)
                data=np.column_stack((gx,gy)) @ inverse.T+offset
                inside=np.isfinite(data).all(axis=1)&(data>=0).all(axis=1)&(data<dims).all(axis=1)
                for scenario_index,count in enumerate(inside.reshape(len(scenarios),-1).sum(axis=1)):
                    if count:
                        footprints[band][scenario_index][tile_id]=int(count)
                covering_tile[inside]=tile_number
                overlap+=inside
                best=np.maximum(best,np.where(inside,np.minimum(data,dims-data).min(axis=1),-np.inf))
            blocks=overlap.reshape(len(scenarios),-1)
            covered[band]=(blocks>0).sum(axis=1)
            redundant[band]=(blocks>1).sum(axis=1)
            unique_tiles=covering_tile.reshape(len(scenarios),-1)
            losses=[]
            for counts,tile_ids in zip(blocks,unique_tiles):
                unique=tile_ids[counts==1]
                if (unique<0).any():
                    raise ValueError("A uniquely covered point has no tile")
                per_tile=np.bincount(unique,minlength=len(tiles))
                losses.append({"maximum":int(per_tile.max()),
                               "tilesWithLoss":int(np.count_nonzero(per_tile))})
            single_tile_loss[band]=losses
            bounds=best.reshape(len(scenarios),-1).min(axis=1)
            margins[band]=[float(n) if np.isfinite(n) else None for n in bounds]
        expected=1089 if field=="Orion" else 0
        if any(covered[b][0]!=expected for b in catalog):
            raise ValueError("Frozen nominal classification does not reproduce")
        if baseline["pilots"][field]["allFiveBandIntersection"]!=(16641 if field=="Orion" else 0):
            raise ValueError("Pinned prior footprint disagrees")
        for i,(r,a) in enumerate(scenarios):
            rows.append(dict(field=field,angularOffsetArcsec=r,positionAngleDeg=a,
                             covered={b:int(covered[b][i]) for b in catalog},
                             minimumBestTileMargin={b:margins[b][i] for b in catalog},
                             redundant={b:int(redundant[b][i]) for b in catalog},
                             oneTileLoss={b:single_tile_loss[b][i] for b in catalog},
                             tileFootprints={b:footprints[b][i] for b in catalog}))
    report=dict(schema="BKL046_MARS_DECAM_TILE_REFERENCE_V1",planSha256=PLAN,atlasSha256=plan["mars"]["sha256"],
                nominalClassificationReproduced=True,gridPoints=1089,rows=rows,
                atlasPixelsDecoded=False,nativeExecutions=0,admissionRequested=False)
    with (directory/"riscontro.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()
