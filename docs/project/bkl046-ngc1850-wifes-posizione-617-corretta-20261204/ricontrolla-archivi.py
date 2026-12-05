"""Repeat the ESO cone query and reproject the MAST slit for the catalogued source."""
import csv
from hashlib import sha256
from io import StringIO
import json
from math import hypot
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import Request,urlopen

HERE=Path(__file__).parent
PREVIOUS=HERE.parent/"BKL046-NGC1850-spettro-risorsa-CDS-v2-20261204"
sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
from astropy.coordinates import SkyCoord,SkyOffsetFrame


def table(raw):
    return list(csv.DictReader(StringIO(raw.decode("utf-8-sig"))))


def read(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def write_once(path, raw):
    if path.exists():
        if path.read_bytes()!=raw:
            raise ValueError(f"Reread differs: {path.name}")
    else:
        with path.open("xb") as file:
            file.write(raw)


def main():
    report=Path(sys.argv[1])
    target=json.loads((HERE/"riscontro-identita-e-geometria.json").read_bytes())
    if target["gaiaSource"]!="4661271076597871488":
        raise ValueError("GAIA_TARGET")
    ra,dec=target["targetIcrsDegrees"]
    q=("SELECT TOP 250 obs_publisher_did, obs_collection, obs_id, target_name, instrument_name, "
       "dataproduct_type, s_ra,s_dec,s_fov,s_region,t_min,t_max,t_exptime,em_min,em_max,"
       "em_res_power,access_url,access_estsize,proposal_id\nFROM ivoa.ObsCore\n"
       "WHERE dataproduct_type IN ('cube','spectrum') AND em_min < 6.55E-7 AND em_max > 6.75E-7\n"
       f"AND 1=INTERSECTS(s_region,CIRCLE('ICRS',{ra:.12f},{dec:.12f},0.00055))\n"
       "ORDER BY t_min ASC,obs_publisher_did ASC\n")
    write_once(HERE/"eso-617.adql",q.encode())
    eso_file=HERE/"eso-617.csv"
    if eso_file.exists():
        raw=eso_file.read_bytes()
    else:
        url="https://archive.eso.org/tap_obs/sync"
        payload=urlencode({"REQUEST":"doQuery","LANG":"ADQL","FORMAT":"csv","QUERY":q}).encode()
        with urlopen(Request(url,data=payload),timeout=30) as reply:
            raw=reply.read(4_000_001)
        if len(raw)>4_000_000 or b"obs_publisher_did" not in raw.splitlines()[0]:
            raise ValueError("ESO_SCHEMA")
        write_once(eso_file,raw)
    current=table(raw)
    past=table(read(PREVIOUS/"eso-new.csv","43d3d25975a22f754fd62927baf23be0b88381b256d4f11bd9b6dcaefa27c45b"))
    ids=set(row["obs_publisher_did"] for row in current)
    old=set(row["obs_publisher_did"] for row in past)
    if len(ids)!=len(current) or len(current)==250:
        raise ValueError("ESO_TRUNCATED_OR_DUPLICATED")
    mast=table(read(PREVIOUS/"mast-tap-both-bands.csv","4a52e40e928be60993b6846fcc152f2a5a6e41c21381c4ab2fe56d224921e083"))
    origin=SkyCoord(ra,dec,unit="deg")
    stis=[]
    for row in mast:
        fields=row["s_region"].split()
        if fields[0]!="POLYGON":
            raise ValueError("MAST_REGION")
        vals=list(map(float,fields[1:]))
        coordinates=SkyCoord(vals[::2],vals[1::2],unit="deg").transform_to(SkyOffsetFrame(origin=origin))
        polygon=list(zip(coordinates.lon.wrap_at("180d").arcsec.tolist(),coordinates.lat.arcsec.tolist()))
        crossings=[]
        distances=[]
        for (x,y),(u,v) in zip(polygon,polygon[1:]+polygon[:1],strict=True):
            if (y>0)!=(v>0):
                crossings.append(x-y*(u-x)/(v-y))
            dx,dy=u-x,v-y
            norm=dx*dx+dy*dy
            t=min(1.,max(0.,-(x*dx+y*dy)/norm)) if norm else 0
            distances.append(hypot(x+t*dx,y+t*dy))
        inside=sum(x>0 for x in crossings)%2==1
        stis.append({"observation":row["obs_id"],"instrument":row["instrument_name"],
                     "insideFootprint":inside,"nearestEdgeArcsec":min(distances)})
    result={"schema":"BKL046_NGC1850_ARCHIVE_REQUERY_CORRECT_ID_V1","icrs":[ra,dec],
            "gaiaSource":target["gaiaSource"],"eso":{"products":len(current),"instruments":sorted(set(
            row["instrument_name"] for row in current)),"differentFromEarlierWrongCone":sorted(ids-old),
            "goneFromEarlierWrongCone":sorted(old-ids),"tableSha256":sha256(raw).hexdigest()},
            "mastSameSearchRectangleReprojected":stis,"independentSpectrumVerified":False}
    write_once(report,(json.dumps(result,sort_keys=True,indent=2)+"\n").encode())
    print(json.dumps(result,sort_keys=True))


if __name__=="__main__":
    main()
