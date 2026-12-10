"""Verify an original NOIRLab file and supply its primary and S12 HDU bytes."""

from hashlib import md5
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlsplit
from urllib.request import urlopen


ORIGIN = "https://astroarchive.noirlab.edu"
LIMIT = 650_000_000
HDU_LIMIT = 32 * 1024 * 1024


def original_hdus(request, *, timeout, fits, scratch):
    if not isinstance(request, str) or "?hdus=" not in request:
        return urlopen(request, timeout=timeout)
    parsed = urlsplit(request)
    if (parsed.scheme, parsed.hostname) != ("https", "astroarchive.noirlab.edu"):
        raise ValueError("Unexpected archive origin")
    _, api, retrieve, identifier, tail = parsed.path.split("/")
    if (api, retrieve, tail) != ("api", "retrieve", ""):
        raise ValueError("Unexpected archive path")
    only, = parse_qs(parsed.query, strict_parsing=True)["hdus"]
    primary, detector = map(int, only.split(","))
    if primary != 0 or not 1 <= detector <= 70:
        raise ValueError("Unexpected requested HDU indices")
    original_url = f"{ORIGIN}/api/retrieve/{identifier}/"
    checksum = md5(usedforsecurity=False)
    with TemporaryDirectory(dir=scratch, prefix="noirlab-original-") as work:
        path = Path(work) / "original.fits"
        with path.open("xb") as file, urlopen(original_url, timeout=60) as response:
            size = int(response.headers["Content-Length"])
            if not 0 < size <= LIMIT:
                raise ValueError("Original archive file outside expected size")
            count = 0
            while chunk := response.read(1024 * 1024):
                count += len(chunk)
                if count > size:
                    raise ValueError("Original archive file exceeds declared size")
                file.write(chunk)
                checksum.update(chunk)
        if count != size or checksum.hexdigest() != identifier:
            raise ValueError("Original NOIRLab file does not match the archive MD5")
        result = BytesIO()
        with path.open("rb") as file, fits.open(path, memmap=False, disable_image_compression=True) as images:
            if images[detector].name != "S12" or images[detector].header["CCDNUM"] != 23:
                raise ValueError("S12 index differs in verified original")
            for index in (primary, detector):
                position = images.fileinfo(index)
                length = position["datLoc"] + position["datSpan"] - position["hdrLoc"]
                if not 0 < length <= HDU_LIMIT or result.tell() + length > HDU_LIMIT:
                    raise ValueError("Extracted HDUs exceed the bound")
                file.seek(position["hdrLoc"])
                raw = file.read(length)
                if len(raw) != length:
                    raise ValueError("Incomplete HDU")
                result.write(raw)
        result.seek(0)
        return result
