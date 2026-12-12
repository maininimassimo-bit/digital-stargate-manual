import html
import json
import re
from hashlib import sha256
from pathlib import Path
import sys
import xml.etree.ElementTree as ET


def main():
    directory,runtime,archive=map(Path,sys.argv[1:])
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy import units as u
    from astropy.coordinates import SkyCoord

    raw = archive/"BKL046-N11-DeMCELS-trasferimento-20261203"/"protocollo.json"
    bytes_ = raw.read_bytes()
    if sha256(bytes_).hexdigest()!="d8433d4dc4daf57563568ea737699c83095698f3894040075785d09b80a7de31":
        raise ValueError("Frozen continuum comparison geometry changed")
    ra,dec=json.loads(bytes_)["centers"]["N11B"]
    center=SkyCoord(ra=ra*u.deg,dec=dec*u.deg)
    axis=np.arange(-8,8.125,.25)
    x,y=[v.ravel() for v in np.meshgrid(axis,axis)]
    radius=np.hypot(x,y)
    regions=(radius<=3,radius<=5,(radius>=6)&(radius<=8))

    rows=[]
    responses={}
    for instrument in ("wfpc2","acs","wfc3"):
        path=directory/(instrument+".xml")
        raw=path.read_bytes()
        doc=ET.fromstring(raw)
        fields=[column.attrib["name"] for column in doc.findall(".//{*}FIELD")]
        responses[instrument]=dict(sha256=sha256(raw).hexdigest(),query=
            "https://hla.stsci.edu/cgi-bin/hlaSIAP.cgi?POS=74.2,-66.405&SIZE=0.018&inst="+instrument)
        for row in doc.findall(".//{*}TR"):
            data=dict(zip(fields,[cell.text or "" for cell in row.findall("{*}TD")],strict=True))
            if data["Level"] not in ("2","3") or data["Spectral_Elt"]=="detection":
                continue
            components=re.split(r"\bPolygon\s+J2000\b",data["regionSTCS"])
            if len(components)<2 or components[0].strip():
                raise ValueError("Unexpected footprint geometry")
            inside=np.zeros(len(radius),dtype=bool)
            for vertices in components[1:]:
                ra_list,dec_list=np.array(vertices.split(),dtype=float).reshape(-1,2).T
                polygon=SkyCoord(ra=ra_list*u.deg,dec=dec_list*u.deg).transform_to(center.skyoffset_frame())
                xx=polygon.lon.wrap_at(180*u.deg).arcsec
                yy=polygon.lat.arcsec
                piece=np.zeros(len(radius),dtype=bool)
                for a,b,c,d in zip(xx,yy,np.roll(xx,-1),np.roll(yy,-1),strict=True):
                    if b!=d:
                        piece^=((b>y)!=(d>y)) & (x<a+(y-b)*(c-a)/(d-b))
                inside|=piece
            rows.append(dict(instrument=instrument,dataset=data["Dataset"],visit=data["VisitNum"],filter=data["Spectral_Elt"],
                             proposal=data["PropID"],geometryFractions=[float(inside[r].mean()) for r in regions],
                             download=html.unescape(data["URL"])))
    report=dict(schema="BKL046_N11B_HLA_CONTINUUM_GEOMETRY_V1",responses=responses,rows=rows,
                regions=["aperture3","aperture5","annulus6to8"],pixelQualityApplied=False,nativeExecutions=0)
    with (directory/"geometria.json").open("x", encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")
    for item in rows:
        print(item["dataset"],item["geometryFractions"])


if __name__=="__main__":
    main()

