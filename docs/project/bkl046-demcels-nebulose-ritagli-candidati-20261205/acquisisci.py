"""Acquire DeMCELS line-map and N662 cutouts at three independently resolved HST targets."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.error import HTTPError
from urllib.request import urlopen
import xml.etree.ElementTree as ET

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS


HOST = "datalab.noirlab.edu"
STSCI = "https://archive.stsci.edu/hst/mcpn/lmc_class.html"
TARGETS = {
    "SMP27": ("05:07:54.90", "-66:57:46.1", [0.76]),
    "SMP58": ("05:24:20.81", "-70:05:01.9", [0.23]),
    "SMP78": ("05:34:21.31", "-68:58:24.7", [0.54, 0.42]),
}
PRODUCT = re.compile(r"(LMC_c\d+_T\d+)\.(ha_sub_r|N662\.t\d+)\.dr01\.fits")


def request(url, limit):
    requested = urlsplit(url)
    if (requested.scheme,requested.netloc) != ("https",HOST):
        raise ValueError(f"Unexpected data endpoint: {requested.netloc}")
    for attempt in range(2):
        try:
            with urlopen(url, timeout=30) as resp:
                if urlsplit(resp.geturl()).netloc != HOST:
                    raise ValueError("Unexpected redirect")
                raw = resp.read(limit+1)
            break
        except HTTPError as exc:
            if exc.code < 500 or attempt:
                raise
    if not raw or len(raw)>limit:
        raise ValueError("Unexpected response size")
    return raw


def acquire(directory, target, row):
    ra,dec,size = row
    position = SkyCoord(ra,dec,unit=("hourangle","deg"))
    pos = f"{position.ra.deg:.9f},{position.dec.deg:.9f}"
    sia = f"https://{HOST}/sia/demcels_dr1?" + urlencode(dict(POS=pos,SIZE="0.017,0.017",FORMAT="image/fits"),safe=",/")
    xml = request(sia,2<<20)
    (directory/f"{target}-sia.xml").write_bytes(xml)
    root = ET.fromstring(xml)
    if any(x.get("value") in ("ERROR","OVERFLOW") for x in root.findall(".//{*}INFO")):
        raise ValueError(f"{target}: source inventory query failed")
    fields=[n.attrib["name"] for n in root.findall(".//{*}FIELD")]
    products={}
    for tr in root.findall(".//{*}TR"):
        data = dict(zip(fields,((c.text or "").strip() for c in tr.findall("{*}TD")),strict=True))
        ref,=parse_qs(urlsplit(data["access_url"]).query)["siaRef"]
        decoded=PRODUCT.fullmatch(ref)
        if decoded:
            tile,kind=decoded.groups()
            products.setdefault(tile,{})[kind]=ref
    matched={}
    for tile,products_on_tile in sorted(products.items()):
        narrow = sorted(x for x in products_on_tile if x.startswith("N662"))
        if "ha_sub_r" not in products_on_tile or not narrow:
            continue
        matched[tile] = []
        for kind in ("ha_sub_r", *narrow):
            name=products_on_tile[kind]
            query=urlencode(dict(col="demcels_dr1",siaRef=name,extn=0,POS=pos,SIZE="0.017,0.017"),safe=",/")
            url=f"https://{HOST}/svc/cutout?"+query
            content=request(url,5<<20)
            with fits.HDUList.fromstring(content) as hdus:
                hdus.verify("exception")
                hdu=hdus[0]
                x,y=WCS(hdu.header).celestial.world_to_pixel(position)
                ny,nx=hdu.shape
                inside=bool(8<=x<nx-8 and 8<=y<ny-8)
                file=f"{target}-{name}"
                checks=dict(centerWithinEightPixelMargin=inside,
                            shape=[ny,nx], nominalExposureSeconds=hdu.header["EXPTIME"])
            (directory/file).write_bytes(content)
            matched[tile].append(dict(file=file,sha256=sha256(content).hexdigest(),
                                      bytes=len(content),url=url,kind=kind,**checks))
    return dict(target=target,hstPositionJ2000=[ra,dec],hstPublishedDimensionsArcsec=size,
                hstDimensionsFromOIII=True, query=sia, siaSha256=sha256(xml).hexdigest(), matchedTiles=matched)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    args.output.mkdir()
    reports=[acquire(args.output,key,row) for key,row in TARGETS.items()]
    result=dict(schema="BKL046_DEMCELS_HST_NEBULAE_CUTOUTS_V1",hstCatalogue=STSCI,
                cutoutDegrees=[0.017,0.017], targets=reports, psfReferenceQualified=False,
                scientificClosuresAdded=0)
    destination=args.output/"riscontro.json"
    with destination.open("x", encoding="utf-8",newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")
    print(json.dumps({row["target"]:{k:len(v) for k,v in row["matchedTiles"].items()} for row in reports}))


if __name__=="__main__":
    main()
