"""Screen independent LMC planetary-nebula positions against the frozen DeMCELS cutouts."""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy import units as u
from astropy.wcs import WCS
from astropy.wcs.utils import proj_plane_pixel_scales
import numpy as np


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"{path.name}: source digest differs")
    return raw


def table(path, digest, count):
    text = pinned(path, digest).decode("utf-8")
    rows = list(csv.DictReader([line for line in text.splitlines()
                              if line and not line.startswith("#")],delimiter="\t"))[2:]
    if len(rows) != count:
        raise ValueError("Unexpected catalogue length")
    return [dict(id="RP2006 "+r["[RP2006]"].strip(),
                 ra=float(r["_RAJ2000"]),dec=float(r["_DEJ2000"]),
                 status=r.get("st","known").strip()) for r in rows]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    base = args.archive
    local = Path(__file__).parent
    t6 = "7fd17aaa8aaf4c12c7d8a9d5a212c232fcdd62654046a10a0286421ae4a94595"
    t7 = "735121b6118cf3ff759c0eff8b49a36018155ea586ceddd6f2a106e95f947413"
    records = table(local/"table6.tsv",t6,169)+table(local/"table7.tsv",t7,460)
    for name, ra, dec, status in (
        ("MNC1","05:42:46.80","-69:20:30.0","true"),
        ("MNC2","05:42:43.97","-69:35:34.0","true"),
        ("MNC3","05:41:28.35","-69:43:53.0","possible"),
    ):
        pos = SkyCoord(ra,dec,unit=(u.hourangle,u.deg))
        records.append(dict(id=name,ra=float(pos.ra.deg),dec=float(pos.dec.deg),status=status))
    if len({r["id"] for r in records}) != len(records):
        raise ValueError("Catalogue identifiers are not unique")
    sky = SkyCoord([r["ra"] for r in records],[r["dec"] for r in records],unit="deg")
    dor = base/"BKL046-30Dor-DeMCELS-candidato-fondo-20261203"
    n11 = base/"BKL046-N11-DeMCELS-trasferimento-20261203"
    dor_index = "fb04e426019110df544880096925a03164d139aaf2628c90126389aa6838059b"
    n11_index = "3961adb4f36fed41bcee6328b2e2eaafa1c44d5ba02f460bad2393cef19c0531"
    images = [(dor,row) for row in json.loads(pinned(dor/"ingressi.json",dor_index))["assets"]]
    images += [(n11,row) for row in json.loads(pinned(n11/"acquisizione.json",n11_index))
               if row["kind"] == "ha_sub_r"]
    reports = []
    for directory,row in images:
        name = row.get("filename") or row["name"]
        data = pinned(directory/name,row["sha256"])
        if len(data) != row["bytes"]:
            raise ValueError("Unexpected product length")
        with fits.HDUList.fromstring(data) as image:
            wcs = WCS(image[0].header).celestial
            ny,nx = image[0].data.shape
            x,y = wcs.world_to_pixel(sky)
            inside = np.isfinite(x) & np.isfinite(y) & (x>=-.5) & (x<nx-.5) & (y>=-.5) & (y<ny-.5)
            min_scale = float(min(proj_plane_pixel_scales(wcs))) * 3600
            border = 5 / min_scale
            measurable = inside & (x>=border) & (x<nx-1-border) & (y>=border) & (y<ny-1-border)
            centre = wcs.pixel_to_world((nx-1)/2,(ny-1)/2)
            distances = sky.separation(centre).arcsec
            closest = int(np.argmin(distances))
        reports.append(dict(file=name,sha256=row["sha256"],shape=[ny,nx],
                            inside=[r["id"] for r,k in zip(records,inside,strict=True) if k],
                            insideWithFiveArcsecMargin=[r["id"] for r,k in zip(records,measurable,strict=True) if k],
                            nearestToImageCentre=records[closest]["id"],
                            nearestToImageCentreArcsec=float(distances[closest])))
    summary = dict(schema="BKL046_DEMCELS_INDEPENDENT_NEBULA_CATALOGUE_SCREEN_V1",
                   catalogueRecords=len(records),rpKnownRows=169,rpNewRows=460,
                   additionalWfi30DorRows=3,
                   cataloguePin=dict(table6=t6,table7=t7,wfiTable="https://arxiv.org/abs/1103.1957"),
                   manifestPins=dict(dor=dor_index,n11=n11_index),
                   existingCutouts=reports, psfReferenceQualified=False,scientificClosuresAdded=0)
    payload=json.dumps(summary,indent=2,allow_nan=False)+"\n"
    with args.output.open("x",encoding="utf-8",newline="\n") as out:
        out.write(payload)


if __name__ == "__main__":
    main()
