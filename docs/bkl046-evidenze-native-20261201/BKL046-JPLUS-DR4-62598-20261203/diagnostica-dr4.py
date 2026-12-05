import argparse
import hashlib
import json
import sys
import warnings
from itertools import product
from pathlib import Path
from statistics import median, stdev

parser = argparse.ArgumentParser()
parser.add_argument("runtime", type=Path)
parser.add_argument("frames", type=Path)
args = parser.parse_args()
sys.path.insert(0, str(args.runtime))
import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import FITSFixedWarning, WCS
from astropy.wcs.utils import proj_plane_pixel_scales, skycoord_to_pixel

warnings.filterwarnings("ignore", category=FITSFixedWarning)

RADII = (1.5, 2.25, 3.0)
STARS = {"567": (180.568420144, 28.1626414086),
         "626": (180.848891876, 28.253916925)}
COADD = (0.20397, 0.23071, 0.27646)

for path in sorted(args.frames.glob("*.fits")):
    with fits.open(path) as hdus:
        print(path.name)
        for coords in STARS.values():
            wcs=WCS(hdus["IMAGE"].header).celestial
            x,y=map(float,skycoord_to_pixel(SkyCoord(*coords,unit="deg"),wcs,origin=0))
            ix,iy=round(x),round(y)
            sel=np.s_[iy-16:iy+17,ix-16:ix+17]
            a,b,c,d=(hdus[h].section[sel] for h in ["MASKED_PIXELS","MASK_MODEL","IMAGE","BACKGROUND_MODEL"])
            yy,xx=np.mgrid[iy-16:iy+17,ix-16:ix+17]
            inner=np.hypot(xx-x,yy-y)<=5
            print(x,y,np.unique(np.stack((a[~inner],b[~inner]),axis=1),axis=0,return_counts=True),np.unique(np.stack((a[inner],b[inner]),axis=1),axis=0,return_counts=True),np.nanmin(c),np.nanmax(c),np.nanmin(d),np.nanmax(d))