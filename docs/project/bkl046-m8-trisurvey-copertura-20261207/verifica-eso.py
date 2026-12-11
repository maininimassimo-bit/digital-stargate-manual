"""Verify M8 science cutouts and the weight-map links for the selected triplet."""

from hashlib import sha256
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET


PINS={
    "ha":("NB_659","ADP.2015-05-11T10:19:38.540","ADP.2015-05-11T10:20:21.893",
          "fd07e0f837e5cd42c17bedaf70536ae015301ee5f9c104f9f2fdbc99828c0f2e"),
    "r":("r_SDSS","ADP.2015-05-11T10:20:43.127","ADP.2015-05-11T10:20:30.090",
         "a5c2b7c2b9f94852f3b64c406ece138d793d45ade37252fdc5bd07df46c9d7e1"),
    "i":("i_SDSS","ADP.2015-05-11T10:20:02.233","ADP.2015-05-11T10:20:23.107",
         "f86980facb418dfe29b3cb319d4756a9290b4450a1591c169ba2abad826f772c"),
}


def main(root, folder):
    sys.path.insert(0,str(root/"BKL046-ACS-WFC-runtime-7.2.0"))
    import numpy as np
    from astropy.coordinates import SkyCoord
    from astropy.io import fits
    from astropy.wcs import WCS

    center=SkyCoord(270.9041666667,-24.3866666667,unit="deg")
    samples={}
    for role,(band,product,weight,pin) in PINS.items():
        link=folder/f"datalink-{role}.xml"
        xml=ET.parse(link)
        records=[[td.text for td in row.findall("{*}TD")] for row in xml.findall(".//{*}TR")]
        aux=[r for r in records if r[4]=="#auxiliary" and r[9]=="ANCILLARY.WEIGHTMAP"]
        need_this=[r for r in records if r[4]=="#this"]
        assert len(aux)==len(need_this)==1 and aux[0][1].endswith("/"+weight)
        assert need_this[0][1].endswith("/"+product)
        path=folder/f"sample-{role}.fits"
        assert sha256(path.read_bytes()).hexdigest()==pin
        with fits.open(path,memmap=False) as ff:
            ff.verify("exception")
            images=[hdu for hdu in ff if hdu.data is not None]
            assert len(images)==1 and images[0].data.ndim==2
            data,h=images[0].data,ff[0].header
            wcs=WCS(images[0].header).celestial
            x,y=[float(value) for value in wcs.world_to_pixel(center)]
            assert h["HIERARCH ESO INS FILT1 NAME"]==band
            assert 0<=x<data.shape[1] and 0<=y<data.shape[0]
            samples[band]=dict(product=product,weightProduct=weight,datalinkSha256=sha256(link.read_bytes()).hexdigest(),
                sha256=pin,shape=list(data.shape),centerPixel=[x,y],finitePixels=int(np.isfinite(data).sum()),
                obsDate=h["DATE-OBS"],ccd=images[0].name,
                exposureSeconds=float(h["EXPTIME"]))
    return dict(schema="BKL046_M8_VPHAS_CENTRAL_FITS_V1",samples=samples,
                centralScienceVerified=True,weightMetadataVerified=True,weightPixelsVerified=False)


if __name__=="__main__":
    print(json.dumps(main(*(Path(arg) for arg in sys.argv[1:])),indent=2,sort_keys=True))