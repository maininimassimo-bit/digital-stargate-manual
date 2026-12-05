"""Check common F656N UVIS2 footprints without reading image pixels."""
import hashlib
import io
import json
from pathlib import Path
import sys
import warnings

HEADERS={
    "ib6wd1rrq":("2009-10-20","0c0a505c0873d67e5d8b42f012a2a812d3a477181e5ef67bf318fefe5a3bf7ea"),
    "ib6wd4kvq":("2009-10-22","53551217243b5c813e915847e3549c105ab15c1a39c03b6a5154c36c0ffe8a2c"),
    "ib6wd6e9q":("2009-10-26","e7fe9c73b1b61d39e50f234830d6d14019475a9c81b431bff8c6656314076af8"),
    "ib6wr8jhq":("2009-10-27","dc7bcf80e5a450efedc164a5cc8f5409fab08d93c6a4b6929cd40c94ab0eebae"),
}
PAIRS=(("ib6wd1rrq","ib6wr8jhq"),("ib6wd4kvq","ib6wd6e9q"))
SURVEY_PIN="55d8c32727e1929f9abf96a97ee50ed5414e2e184070d5a3859311f938a4bcb8"


def checked(path,pin):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def header(work,id):
    date,pin=HEADERS[id]
    raw=checked(work/f"{id}-flc.header",pin)
    with io.BytesIO(raw) as stream:
        primary,detector=Header.fromfile(stream),Header.fromfile(stream)
    if (primary["ROOTNAME"].lower()!=id or primary["PROPOSID"]!=11360 or primary["FILTER"]!="F656N"
        or primary["DATE-OBS"]!=date or primary["PCTECORR"]!="COMPLETE" or primary["SUBARRAY"]
        or detector["EXTNAME"]!="SCI" or detector["CCDCHIP"]!=2):
        raise ValueError(f"Header identity mismatch: {id}")
    dimensions=(detector["NAXIS1"],detector["NAXIS2"])
    for key in list(detector):
        if key.startswith(("D2IM","CPDIS","DP1","DP2")):
            del detector[key]
    wcs=WCS(detector,naxis=2)
    if not wcs.has_celestial:
        raise ValueError("Invalid WCS")
    return wcs,dimensions,dict(program=primary["PROPOSID"],date=date,
                               mjd=primary["EXPSTART"],exposure=primary["EXPTIME"],
                               shape=list(dimensions),headerSha256=pin)


def overlap(a,b):
    transform,(sx,sy),_=a
    wcs,(tx,ty),_=b
    x,y=np.meshgrid(np.linspace(13,sx-14,51),np.linspace(13,sy-14,51))
    xy=np.column_stack((x.ravel(),y.ravel()))
    world=transform.all_pix2world(xy,0)
    px,py=wcs.all_world2pix(world,0,quiet=True).T
    keep=(px>=13)&(py>=13)&(px<tx-13)&(py<ty-13)
    return dict(commonGridPoints=int(keep.sum()),totalGridPoints=len(keep))


def main(root,work):
    p=root/"BKL046-SPCC-WFC3-campi-v666/F656N-response.json"
    catalogue=json.loads(checked(p,SURVEY_PIN))
    rows=catalogue["results"]
    if catalogue["totalResults"]!=len(rows):
        raise ValueError("Truncated survey")
    available={row["sci_data_set_name"].lower():row for row in rows
               if row["sci_targname"].strip()=="30-DOR" and row["sci_pep_id"]==11360}
    seen={id:header(work,id) for id in sorted(HEADERS)}
    for id,(_,_,info) in seen.items():
        row=available[id]
        if (row["sci_actual_duration"]!=info["exposure"]
            or not row["sci_start_time"].startswith(info["date"])):
            raise ValueError("MAST and FITS metadata disagree")
    print(json.dumps(dict(schema="BKL046-F656N-30Dor-geometry-v702",surveySha256=SURVEY_PIN,
                          headers={k:v[2] for k,v in seen.items()},
                          pairs=[dict(first=a,second=b,forward=overlap(seen[a],seen[b]),
                                      reverse=overlap(seen[b],seen[a])) for a,b in PAIRS],
                          detectorLookupDistortionApplied=False,scientificClosures=0),
                     indent=2,allow_nan=False))


if __name__=="__main__":
    sys.path.insert(0,sys.argv[3])
    import numpy as np
    from astropy.io.fits import Header
    from astropy.wcs import FITSFixedWarning,WCS
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    main(Path(sys.argv[1]),Path(sys.argv[2]))
