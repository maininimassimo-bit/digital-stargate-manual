"""Verify the frozen, uncompressed DECam XISF diagnostic products."""
from hashlib import sha256
from io import BytesIO
import re
import struct
import xml.etree.ElementTree as ET

from astropy.io import fits
from astropy.wcs import WCS
import numpy as np

WIDTH, HEIGHT = 2046, 4094
SAMPLES = WIDTH * HEIGHT
NS = "{http://www.pixinsight.com/xisf}"
PIN = {
    "Orion":"bc354fee58fc6a7841f01ef3cba34c4452d41678d3262acdf47e856e923548d1",
    "M20":"298d256b6a64455461c318a2a77b184a68db9b660f1eb5565270667326da475f",
}
ORION_DIFFERENTIAL_PINS = {
    "original": PIN["Orion"],
    "gradientOnly": "65c94c5a8f71b30212690ead890711f3a855b4ebf50f17d0881d8ca6bd3bf1d6",
    "gradientAndSources": "4a0aa48062c14600c7b28e4e2d32fb546f303b3779a32b7434b5d8d3f6d4a208",
}
KEYWORDS = ("CCDNUM", "DETPOS", "FILTER", "EXPTIME", "DATE-OBS", "TIMESYS", "MJD-OBS")

def input_pin(field, arm=None):
    if arm is None and field in PIN:
        return PIN[field]
    if field == "Orion" and arm in ORION_DIFFERENTIAL_PINS:
        return ORION_DIFFERENTIAL_PINS[arm]
    return None

def source(field, raw, *, arm=None):
    if sha256(raw).hexdigest() != input_pin(field, arm):
        raise ValueError("XISF_INPUT_PIN")
    with fits.open(BytesIO(raw),checksum=True,memmap=False) as stack:
        if len(stack)!=1 or stack[0].verify_checksum()!=1 or stack[0].verify_datasum()!=1:
            raise ValueError("XISF_SOURCE_CHECKSUM")
        original=stack[0]
        if original.header["BITPIX"] != -32 or original.data.shape!=(HEIGHT,WIDTH):
            raise ValueError("XISF_SOURCE_FORMAT")
        return original.header.copy(),original.data.copy()

def product(raw):
    if len(raw)<16 or raw[:8]!=b"XISF0100":
        raise ValueError("XISF_SIGNATURE")
    length,reserved=struct.unpack_from("<II",raw,8)
    if reserved!=0 or not 1<=length<=1024**2 or length+16>len(raw):
        raise ValueError("XISF_HEADER_LENGTH")
    xml=raw[16:16+length]
    if b"<!DOCTYPE" in xml.upper() or b"<!ENTITY" in xml.upper():
        raise ValueError("XISF_XML_DTD")
    root=ET.fromstring(xml)
    imgs=root.findall(NS+"Image")
    if root.tag!=NS+"xisf" or root.get("version")!="1.0" or len(imgs)!=1:
        raise ValueError("XISF_IMAGE_COUNT_OR_VERSION")
    im=imgs[0]
    if im.get("geometry")!=f"{WIDTH}:{HEIGHT}:1" or im.get("colorSpace","Gray")!="Gray":
        raise ValueError("XISF_GEOMETRY")
    if im.get("pixelStorage","Planar") not in ("Planar","Normal"):
        raise ValueError("XISF_PIXEL_STORAGE")
    if im.get("compression") is not None:
        raise ValueError("XISF_COMPRESSED_IMAGE")
    order={"little":"<","big":">"}.get(im.get("byteOrder","little"))
    code={"Float32":"f4","Float64":"f8"}.get(im.get("sampleFormat"))
    if order is None or code is None:
        raise ValueError("XISF_SAMPLE_FORMAT")
    dtype=np.dtype(order+code)
    location=re.fullmatch(r"attachment:([0-9]{1,12}):([0-9]{1,12})",im.get("location",""))
    if not location:
        raise ValueError("XISF_LOCATION")
    offset,size=map(int,location.groups())
    if not 16+length<=offset or size!=SAMPLES*dtype.itemsize or offset+size>len(raw):
        raise ValueError("XISF_BLOCK_BOUNDS")
    checksum=im.get("checksum")
    if checksum is not None:
        wanted=re.fullmatch(r"sha-?256:([a-fA-F0-9]{64})",checksum)
        if not wanted or sha256(memoryview(raw)[offset:offset+size]).hexdigest()!=wanted[1].lower():
            raise ValueError("XISF_ATTACHMENT_CHECKSUM")

    header=fits.Header()
    for element in im.findall(NS+"FITSKeyword"):
        name,text=element.get("name"),element.get("value")
        if not name or text is None:
            raise ValueError("XISF_FITS_CARD")
        if name in ("COMMENT","HISTORY","CONTINUE","CHECKSUM","DATASUM"):
            continue
        if name in header:
            raise ValueError("XISF_FITS_DUPLICATE")
        card=fits.Card.fromstring(f"{name:<8}= {text}")
        if card.keyword!=name:
            raise ValueError("XISF_FITS_CARD")
        header.append(card)
    plane=np.frombuffer(raw,dtype=dtype,count=SAMPLES,offset=offset).reshape(HEIGHT,WIDTH)
    return header,plane

def verify(field, fits_bytes, xisf_bytes, expected_xisf_sha256, *, arm=None):
    if sha256(xisf_bytes).hexdigest()!=expected_xisf_sha256:
        raise ValueError("XISF_OUTPUT_PIN")
    left_header,left=source(field,fits_bytes,arm=arm)
    right_header,right=product(xisf_bytes)
    if any(left_header.get(key) is None or left_header[key]!=right_header.get(key) for key in KEYWORDS):
        raise ValueError("XISF_OBSERVATION_METADATA")
    if not np.isfinite(left).all() or not np.isfinite(right).all():
        raise ValueError("XISF_NONFINITE")
    if not np.array_equal(left,right) or np.any((left==0)&(np.signbit(left)!=np.signbit(right))):
        raise ValueError("XISF_PIXELS_CHANGED")
    x,y=np.meshgrid(np.linspace(0,WIDTH-1,33),np.linspace(0,HEIGHT-1,33))
    a,b=(WCS(header,naxis=2).celestial for header in (left_header,right_header))
    if not a.has_celestial or not b.has_celestial:
        raise ValueError("XISF_WCS_MISSING")
    separation=a.pixel_to_world(x,y).separation(b.pixel_to_world(x,y)).arcsec
    if not np.isfinite(separation).all() or np.max(separation)>1e-6:
        raise ValueError("XISF_WCS_DRIFT")
    result = dict(field=field,inputFitsSha256=input_pin(field, arm),xisfSha256=expected_xisf_sha256,
                  samplesCompared=SAMPLES,wcsKeywordSamples=separation.size,
                  wcsKeywordMaximumArcsec=float(np.max(separation)),pixelValuesEqual=True,
                  sampleType=right.dtype.name)
    if arm is not None:
        result["arm"] = arm
    return result
