"""Offline candidate for sealing a single signed-float MARS FITS witness."""
from hashlib import sha256
from io import BytesIO

from astropy.io import fits


MAX_BYTES = 32768
CARD_NAMES = {"CHECKSUM", "DATASUM"}


def digest(raw):
    return sha256(raw).hexdigest()


def cards(header):
    return [card.image for card in header.cards if card.keyword not in CARD_NAMES]


def image_header(raw):
    with fits.open(BytesIO(raw), memmap=False, do_not_scale_image_data=True) as hdus:
        if len(hdus) != 1 or not isinstance(hdus[0], fits.PrimaryHDU):
            raise ValueError("MARS_CHECKSUM_SINGLE_PRIMARY")
        hdu = hdus[0]
        hdus.verify("exception")
        if (hdu.header["NAXIS"], hdu.header["NAXIS1"], hdu.header["NAXIS2"],
            hdu.header["BITPIX"]) != (2, 17, 11, -32):
            raise ValueError("MARS_CHECKSUM_IMAGE_LAYOUT")
        info = hdu.fileinfo()
        start = info["datLoc"]
        if start + info["datSpan"] != len(raw):
            raise ValueError("MARS_CHECKSUM_EXACT_LENGTH")
        return hdu.header.copy(), start


def add_missing_checksums(raw, expected_sha256):
    """Return a separate byte stream, preserving all non-checksum cards and data blocks."""
    if not 0 < len(raw) <= MAX_BYTES or digest(raw) != expected_sha256:
        raise ValueError("MARS_CHECKSUM_INPUT_PIN")
    header, data_start = image_header(raw)
    if CARD_NAMES & set(header):
        raise ValueError("MARS_CHECKSUM_PREEXISTING_CARD")
    with fits.open(BytesIO(raw), memmap=False, do_not_scale_image_data=True) as hdus:
        hdu = hdus[0]
        hdu.add_checksum(when="BKL046 MARS checksum candidate")
        checksum_header = hdu.header.tostring(endcard=True, padding=True).encode("ascii")
    sealed = checksum_header + raw[data_start:]
    if len(sealed) > MAX_BYTES:
        raise ValueError("MARS_CHECKSUM_OUTPUT_LENGTH")
    sealed_header, sealed_data_start = image_header(sealed)
    if cards(header) != cards(sealed_header) or raw[data_start:] != sealed[sealed_data_start:]:
        raise ValueError("MARS_CHECKSUM_CHANGED_PAYLOAD")
    with fits.open(BytesIO(sealed), memmap=False, do_not_scale_image_data=True) as hdus:
        if hdus[0].verify_checksum() != 1 or hdus[0].verify_datasum() != 1:
            raise ValueError("MARS_CHECKSUM_INVALID_RESULT")
    return sealed

