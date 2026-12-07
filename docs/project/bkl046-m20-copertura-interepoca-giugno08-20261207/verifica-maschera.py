"""Compare the recovered IRSA full mask with the previously archived cutout."""

from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


def main(root, files):
    sys.path.insert(0,str(root/"BKL046-ACS-WFC-runtime-7.2.0"))
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import WCS

    align=root/"BKL046-ZTF-Flat-Substitution-20261207/misura.py"
    assert sha256(align.read_bytes()).hexdigest()=="596acfaebc8a18c52d72fd8eb1d1769cde4bd0bcc76a8c2e599e4716925a59ca"
    offset=runpy.run_path(str(align))["offset_from_wcs"]
    expected=("5091033e732c8b64dc554e112ff1fe44334661c3fc730c8d7deb7c4e3e9da023",
              "d918e94221ac23b591345540017655ccd497a2598779c2991ac2c8de29cfb53f",
              "45e8d4af1a07a0ad44c17ab34c7813f0b6bae23f787952268757ef92dbe71543")
    assert tuple(sha256(file.read_bytes()).hexdigest() for file in files)==expected
    with fits.open(files[0],memmap=False) as ff, fits.open(files[1],memmap=False) as mf, fits.open(files[2],memmap=False) as sf:
        for hdus in (ff,mf,sf):
            hdus.verify("exception")
        full,cut,img=(hdus[0] for hdus in (ff,mf,sf))
        assert full.data.shape==(3080,3072)
        assert full.header["ORIGNAME"]==cut.header["ORIGNAME"]==img.header["ORIGNAME"]
        assert full.header["OBSJD"]==cut.header["OBSJD"]==img.header["OBSJD"]
        x,y,error=offset(full.header,cut.header,cut.data.shape,WCS,np)
        dx,dy,err=offset(cut.header,img.header,img.data.shape,WCS,np)
        assert np.array_equal(full.data[y:y+cut.data.shape[0],x:x+cut.data.shape[1]],cut.data)
        assert max(error,err)<=0.001
        return dict(maskFullSha256=expected[0],maskCutSha256=expected[1],identicalPixels=int(cut.data.size),
                    fullToCutOffset=[x,y],cutToScienceOffset=[dx,dy],maximumWcsErrorArcsec=max(error,err))


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1]),[Path(arg) for arg in sys.argv[2:]]),indent=2))