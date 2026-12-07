"""Audit red XMARS index search circles against the pinned Orion and M20 FITS footprints."""
from hashlib import file_digest,sha256
import json
from itertools import product
from math import acos, atan, cos, degrees, hypot, isfinite, radians, sin
from pathlib import Path
import re
import struct
import xml.etree.ElementTree as ET

ATLAS=Path("U:/coordinatore-r4-bkl046/MARS-DR2-download/MARS-DR2-1.0.3-s08.xmars")
ATLAS_SHA="ac1e1ef999c63e82aa8c2b1630f229e61deb3d704fcd48cff06ad3f828620f19"
STATIC=Path("O:/BKL046-MARS-ZTF-Ingressi-Piano-v9-20261207/candidato/piano-statico.json")
STATIC_SHA="974d8d14180eb65727b6d55805b705a0383fc10d8f3587df2f887ec869dccb12"
MGC=Path("C:/Program Files/PixInsight/bin/MultiscaleProcessing-pxm.dll")
MGC_SHA="f22caab0b24fdb7d5da24891b48b7664b37ff3163a0ebff8c1a540a94d094a3f"
NAMESPACE={"m":"http://www.pixinsight.com/xmars"}
MONOMIAL={0:(0,0),1:(1,0),2:(0,1),4:(2,0),5:(1,1),6:(0,2),
          7:(3,0),8:(2,1),9:(1,2),10:(0,3),12:(4,0),13:(3,1),14:(2,2),15:(1,3),16:(0,4)}
NATIVE_PREFIX=b"No reference data found for filter '"


def need(ok,message):
    if not ok:
        raise ValueError(message)


def read_atlas(path):
    with path.open("rb") as source:
        need(file_digest(source,"sha256").hexdigest()==ATLAS_SHA,"XMARS_PIN")
        source.seek(0)
        header=source.read(16)
        length,reserved=struct.unpack("<II",header[8:])
        need(header[:8]==b"MARS0100" and reserved==0 and 0<length<=2**20,"XMARS_HEADER")
        xml=source.read(length)
    need(len(xml)==length and b"<!DOCTYPE" not in xml.upper() and b"<!ENTITY" not in xml.upper(),
         "XMARS_XML")
    root=ET.fromstring(xml)
    groups=root.findall("m:Group",NAMESPACE)
    need(root.tag=="{"+NAMESPACE["m"]+"}xmars" and root.get("version")=="1.0" and
         len(groups)==len({group.get("filter") for group in groups})==5,"XMARS_GROUPS")
    results={}
    for group in groups:
        rows=[]
        for item in group:
            need(item.tag=="{"+NAMESPACE["m"]+"}Image","XMARS_IMAGE_TAG")
            row=tuple(float(item.attrib[name]) for name in ("centerRA","centerDec","searchRadius"))
            need(all(isfinite(value) for value in row) and 0<=row[0]<360 and
                -90<=row[1]<=90 and 0<row[2]<=90,"XMARS_SEARCH_CIRCLE")
            rows.append(row)
        need(len(rows)>0,"XMARS_EMPTY_GROUP")
        results[group.attrib["filter"]]=rows
    return results,sha256(xml).hexdigest()


def read_header(item):
    path=Path(item["inputFits"])
    with path.open("rb") as source:
        need(file_digest(source,"sha256").hexdigest()==item["inputFitsSha256"],"FITS_INPUT_PIN")
        source.seek(0)
        raw=source.read(57600)
    cards={}
    for offset in range(0,len(raw),80):
        line=raw[offset:offset+80]
        key=line[:8].decode("ascii").strip()
        if key=="END":
            break
        if key and line[8:10]==b"= ":
            need(key not in cards,"FITS_DUPLICATE_CARD")
            cards[key]=line[10:].decode("ascii").split(" /",1)[0].strip().strip("'").strip()
    else:
        raise ValueError("FITS_END_MISSING")
    return cards


def field_bound(cards):
    need(tuple(cards[key] for key in ("CTYPE1","CTYPE2","CUNIT1","CUNIT2","RADESYS"))==
        ("RA---TPV","DEC--TPV","deg","deg","ICRS") and cards["NAXIS"]=="2" and
        not any(re.match(r"^(?:LONPOLE|LATPOLE|CDELT[12]|PC[12]_|[AB]P?_|CPDIS|DP[12]|D2IM)",key)
                for key in cards),"FITS_TPV_CONVENTION")
    widths=[int(cards["NAXIS"+str(i)]) for i in (1,2)]
    reference=[float(cards["CRPIX"+str(i)]) for i in (1,2)]
    matrix=[[float(cards[f"CD{i}_{j}"]) for j in (1,2)] for i in (1,2)]
    corners=product(*[(.5-ref,n+.5-ref) for n,ref in zip(widths,reference,strict=True)])
    plane=[tuple(sum(a*b for a,b in zip(row,corner,strict=True)) for row in matrix)
           for corner in corners]
    bounds=[max(abs(row[i]) for row in plane) for i in (0,1)]
    distorted=[]
    for axis in (1,2):
        prefix=f"PV{axis}_"
        coeff={int(key[len(prefix):]):float(value) for key,value in cards.items() if key.startswith(prefix)}
        need(1 in coeff and coeff.keys()<=MONOMIAL.keys() and all(isfinite(x) for x in coeff.values()),
             "FITS_TPV_UNSUPPORTED")
        x,y=bounds if axis==1 else bounds[::-1]
        distorted.append(sum(abs(value)*x**MONOMIAL[index][0]*y**MONOMIAL[index][1] for index,value in coeff.items()))
    return tuple(float(cards[f"CRVAL{i}"]) for i in (1,2)),degrees(atan(radians(hypot(*distorted))))+1e-8


def angle(a,b):
    ra1,dec1=map(radians,a)
    ra2,dec2=map(radians,b)
    dot=sin(dec1)*sin(dec2)+cos(dec1)*cos(dec2)*cos(ra1-ra2)
    return degrees(acos(max(-1,min(1,dot))))


def result():
    static_bytes=STATIC.read_bytes()
    need(sha256(static_bytes).hexdigest()==STATIC_SHA,"STATIC_PLAN_PIN")
    static=json.loads(static_bytes)
    groups,header=read_atlas(ATLAS)
    module=MGC.read_bytes()
    need(sha256(module).hexdigest()==MGC_SHA and module.count(NATIVE_PREFIX)==1,"MGC_NATIVE_STRING_PIN")
    fields={}
    for name,item in static["fields"].items():
        center,radius=field_bound(read_header(item))
        terms=[(angle(center,(ra,dec))-ref_radius,ra,dec,ref_radius) for ra,dec,ref_radius in groups["R"]]
        nearest=min(terms)
        fields[name]=dict(inputSha256=item["inputFitsSha256"],fieldBoundDeg=radius,
            targetCenterDeg=center,nearestDeclaredCircleDeg=nearest,
            lowerSeparationFromAllCirclesDeg=nearest[0]-radius,
            disjointFromDeclaredCircleCount=sum(margin>radius for margin,*_ in terms),
            containedInDeclaredCircleCount=sum(margin<-radius for margin,*_ in terms))
    need(fields["M20"]["disjointFromDeclaredCircleCount"]==len(groups["R"]) and
         fields["Orion"]["containedInDeclaredCircleCount"]>0,"DECLARED_INDEX_CONTROL")
    return dict(atlasSha256=ATLAS_SHA,atlasXmlSha256=header,searchFilter="R",
        groupCounts={group:len(rows) for group,rows in groups.items()},fields=fields,
        moduleSha256=MGC_SHA,templateOffset=module.index(NATIVE_PREFIX),templatePrefix=NATIVE_PREFIX.decode("ascii"),
        basis="Declared XMARS search circles and conservative continuous TPV field envelope",
        nativeConsoleObserved=False,pixInsightStarted=False,admissionRequested=False,scientificClosures=0)


if __name__=="__main__":
    print(json.dumps(result(),indent=2))
