import csv,io,json,math,sys
from hashlib import file_digest,sha256
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

CAPTURE="52f22fce342661da0e0b1b4bcfcc299411b5043251d4b1a031a19e960a34f4f8"
ENDPOINT="https://gaia.ari.uni-heidelberg.de/tap/sync"
COLUMNS=("source_id","ra","dec","ref_epoch","pmra","pmdec","parallax","ra_error","dec_error",
         "pmra_error","pmdec_error","ruwe","phot_g_mean_mag","astrometric_params_solved")

def put(path,raw):
    if path.exists():
        if path.read_bytes()!=raw:
            raise ValueError(f"Pinned capture differs: {path.name}")
    else:
        with path.open("xb") as f:
            f.write(raw)

def main():
    root,parent,dep=map(Path,sys.argv[1:4])
    offline="offline" in sys.argv[4:]
    sys.path.insert(0,str(dep))
    import numpy as np
    from astropy.coordinates import SkyCoord
    from astropy.io import fits
    from astropy.wcs import WCS
    import astropy.units as u
    from astropy.utils.exceptions import AstropyWarning
    import warnings
    warnings.filterwarnings("ignore",category=AstropyWarning)
    source=(parent/"acquisizione.json").read_bytes()
    if sha256(source).hexdigest()!=CAPTURE:
        raise ValueError("Parent acquisition differs")
    row,=[r for r in json.loads(source)["records"] if r["file"]=="ic8sa1zrq_flc.fits"]
    path=parent/"source"/row["file"]
    with path.open("rb") as f:
        if file_digest(f,"sha256").hexdigest()!=row["sha256"]:
            raise ValueError("Anchor FITS differs")
    with fits.open(path,memmap=False) as g:
        sci,=[h for h in g if h.name=="SCI" and h.header["CCDCHIP"]==2]
        wcs=WCS(sci.header,g).celestial
        sy,sx=sci.shape
        center=wcs.pixel_to_world((sx-1)/2,(sy-1)/2).icrs
        sizes=wcs.pixel_to_world(np.array([0,0,sx-1,sx-1]),np.array([0,sy-1,0,sy-1])).icrs
        radius=math.ceil((float(max(center.separation(sizes).deg))+.005)*1e5)/1e5
    if not 0<radius<.1:
        raise ValueError("Unexpected footprint size")
    region=f"CIRCLE('ICRS',{center.ra.deg:.9f},{center.dec.deg:.9f},{radius:.5f})"
    query="SELECT "+",".join(COLUMNS)+"\nFROM gaiadr3.gaia_source\n"
    query+="WHERE 1=CONTAINS(POINT('ICRS',ra,dec),"+region+")\n"
    query+="AND astrometric_params_solved IN (31,95) AND ruwe <= 1.4 AND phot_g_mean_mag <= 21\n"
    query+="AND pmra IS NOT NULL AND pmdec IS NOT NULL\nORDER BY source_id\n"
    put(root/"gaia.adql",query.encode())
    leaf=root/"gaia.csv"
    if leaf.exists():
        data=leaf.read_bytes()
    else:
        if offline:
            raise FileNotFoundError(leaf)
        request=urlencode(dict(REQUEST="doQuery",LANG="ADQL",FORMAT="csv",MAXREC=10000,QUERY=query)).encode()
        with urlopen(ENDPOINT,data=request,timeout=40) as response:
            data=response.read(5*1024**2+1)
    if len(data)>5*1024**2:
        raise ValueError("Archive response exceeds bound")
    reader=csv.DictReader(io.StringIO(data.decode("utf-8-sig")))
    if tuple(reader.fieldnames or ())!=COLUMNS:
        raise ValueError("Unexpected Gaia CSV schema")
    rows=list(reader)
    ids=[int(r["source_id"]) for r in rows]
    if not 0<len(ids)<10000 or ids!=sorted(set(ids)):
        raise ValueError("Gaia response empty, unordered, duplicated or truncated")
    for row in rows:
        if int(row["astrometric_params_solved"]) not in (31,95) or not all(math.isfinite(float(row[k])) for k in
                ("ra","dec","ref_epoch","pmra","pmdec","ruwe","phot_g_mean_mag")):
            raise ValueError("Gaia response row differs from query")
        if float(row["ruwe"])>1.400001 or float(row["phot_g_mean_mag"])>21:
            raise ValueError("Gaia response row violates requested filters")
    put(leaf,data)
    record=dict(release="Gaia DR3",endpoint=ENDPOINT,apertureSearchRadiusDeg=radius,
                centerIcrs=[float(center.ra.deg),float(center.dec.deg)],rows=len(rows),
                sourceSha256=CAPTURE,responseSha256=sha256(data).hexdigest(),querySha256=sha256(query.encode()).hexdigest())
    put(root/"gaia-custodia.json",(json.dumps(record,indent=2,sort_keys=True)+"\n").encode())
    print(json.dumps(record,sort_keys=True),flush=True)
if __name__=="__main__":
    main()
