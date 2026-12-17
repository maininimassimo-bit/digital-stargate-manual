import base64
from hashlib import file_digest,sha256
import json
from pathlib import Path
from struct import unpack
import sys
from xml.etree import ElementTree as ET

import astropy.units as u
from astropy.coordinates import SkyCoord
from astropy.wcs import WCS
import numpy as np


NS={"m":"http://www.pixinsight.com/xmars"}
PREFIX="PCL:AstrometricSolution:"
BANDS={"B":73,"G":73,"Ha":72,"OIII":72,"R":73}
CATALOG="ac1e1ef999c63e82aa8c2b1630f229e61deb3d704fcd48cff06ad3f828620f19"
METADATA="3a23f74b07ae9b2abe7e0eb4846771a5f8a6bd0dd5d101cae4bca1287ed45728"


def check(path, expected):
    with path.open("rb") as stream:
        assert file_digest(stream,"sha256").hexdigest()==expected,path.name
    return path


def rows(path):
    with check(path,CATALOG).open("rb") as stream:
        magic,length,reserved=unpack("<8sII",stream.read(16))
        assert magic==b"MARS0100" and reserved==0 and 0<length<4_194_304
        raw=stream.read(length)
    assert sha256(raw).hexdigest()==METADATA
    groups={g.attrib["filter"]:g.findall("m:Image",NS) for g in ET.fromstring(raw).findall("m:Group",NS)}
    assert {band:len(tiles) for band,tiles in groups.items()}==BANDS
    assert len({tile.attrib["uuid"] for tiles in groups.values() for tile in tiles})==363
    return groups


def geometry(tile):
    props={p.attrib["id"]:p for p in tile.findall("m:AstrometricSolution/m:Property",NS)}
    assert props[PREFIX+"ProjectionSystem"].text=="Gnomonic"
    assert props["Observation:CelestialReferenceSystem"].text=="ICRS"
    def vector(key,size):
        raw=base64.b64decode(props[PREFIX+key].text,validate=True)
        return np.array(unpack("<"+"d"*size,raw))
    ra,dec=vector("ReferenceCelestialCoordinates",2)
    start=vector("ReferenceImageCoordinates",2)
    matrix=vector("LinearTransformationMatrix",4).reshape(2,2)
    assert np.isfinite(matrix).all() and np.linalg.det(matrix)!=0
    width,height=(int(tile.attrib[key]) for key in ("width","height"))
    assert min(width,height)>0
    plane=(np.array([[0,0],[width,0],[width,height],[0,height]])-start)@matrix.T
    radius=float(np.rad2deg(np.arctan(np.deg2rad(np.linalg.norm(plane,axis=1).max()))))
    wcs=WCS(naxis=2)
    wcs.wcs.ctype=["RA---TAN","DEC--TAN"]
    wcs.wcs.radesys="ICRS"
    wcs.wcs.crval=[ra,dec]
    wcs.wcs.crpix=[1,1]
    ref=SkyCoord(ra,dec,unit="deg")
    corners=wcs.pixel_to_world(plane[:,0],plane[:,1]).icrs
    assert abs(float(ref.separation(corners).deg.max())-radius)<1e-8
    return ref,radius,wcs,start,matrix,np.array([width,height])


def main(root, out):
    geom=root/"BKL046-M20-ZTF-Verifica-Identita-Celeste-20261209"/"riscontro.json"
    previous=json.loads(check(geom,"e1495216f7e8c58b22e1e56c4cdaa71eb0b812e53d201b2353c95d1874401108").read_bytes())
    original=SkyCoord(*previous["currentTargetCenterDeg"],unit="deg")
    triffid=SkyCoord(*previous["catalogRaDecDeg"],unit="deg")
    assert not previous["catalogPositionInside"] and original.separation(triffid).deg>1.8
    half=450
    # In offset coordinates cos(distance)=cos(longitude)*cos(latitude).
    radius=float(np.rad2deg(np.arccos(np.cos(np.deg2rad(half/3600))**2)))
    offset_test=triffid.spherical_offsets_by(half*u.arcsec,half*u.arcsec)
    assert abs(radius-triffid.separation(offset_test).deg)<1e-8
    values=np.linspace(-half,half,129)
    x,y=np.meshgrid(values,values)
    sample=triffid.spherical_offsets_by(x.ravel()*u.arcsec,y.ravel()*u.arcsec)
    report={}
    for band,tiles in rows(root/"MARS-DR2-download"/"MARS-DR2-1.0.3-s08.xmars").items():
        cap=[]
        support=np.zeros(sample.size,dtype=bool)
        for tile in tiles:
            ref,tile_radius,wcs,start,transform,dims=geometry(tile)
            distance=float(triffid.separation(ref).deg)
            gap=distance-tile_radius-radius-1e-8
            cap.append((gap,tile.attrib["uuid"],tile_radius,distance))
            actual=np.column_stack(wcs.world_to_pixel(sample))@np.linalg.inv(transform).T+start
            supports=np.isfinite(actual).all(axis=1)&(actual>=0).all(axis=1)&(actual<dims).all(axis=1)
            assert gap<=0 or not supports.any()
            support |= supports
        gap,uid,tile_radius,distance=min(cap)
        report[band]=dict(tiles=len(tiles),disjointCapPairs=sum(entry[0]>0 for entry in cap),
                          minimumGapLowerBoundDeg=gap,boundTile=uid,boundTileRadiusDeg=tile_radius,
                          boundCentreSeparationDeg=distance,sampledPointsCovered=int(support.sum()))
    evidence=dict(schema="BKL046_MARS_S08_TRIFID_CONTINUOUS_GEOMETRY_V1",catalogSha256=CATALOG,metadataSha256=METADATA,
                  centerDeg=previous["catalogRaDecDeg"],halfWidthArcsec=half,fieldCapRadiusDeg=radius,samples=sample.size,
                  tileCount=sum(BANDS.values()),bands=report,
                  entireOffsetSquareDisjoint=all(row["minimumGapLowerBoundDeg"]>0 for row in report.values()),
                  rectangleModel="linear TAN with no further distortion",atlasPixelsDecoded=False,nativeExecutions=0,
                  scientificClosures=0)
    with out.open("x",encoding="utf-8",newline="\n") as stream:
        json.dump(evidence,stream,indent=2,sort_keys=True,allow_nan=False)
        stream.write("\n")


if __name__=="__main__":
    main(*(Path(v) for v in sys.argv[1:]))
