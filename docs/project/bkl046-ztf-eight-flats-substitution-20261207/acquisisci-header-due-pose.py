"""Recover bounded FITS headers from the original full ZTF science products."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.error import URLError
from urllib.parse import urlsplit, urlunsplit
from urllib.request import Request, urlopen

ACQUISITION = "89d7b856c9d2c24017503382e4aa2102ae81da54da2e4b3d4f5131100e70254a"
MAX_BLOCKS = 20


def header(url):
    request = Request(url, headers={"Range": f"bytes=0-{MAX_BLOCKS*2880-1}", "Accept-Encoding": "identity"})
    collected = []
    with urlopen(request, timeout=25) as response:
        if response.status not in (200,206) or response.geturl() != url:
            raise ValueError(f"Unexpected reply: {response.status}")
        for _ in range(MAX_BLOCKS):
            block = response.read(2880)
            if len(block) != 2880:
                raise ValueError("Incomplete FITS header block")
            collected.append(block)
            if any(block[i:i+8] == b"END     " for i in range(0,2880,80)):
                data = b"".join(collected)
                if not data.startswith(b"SIMPLE  ="):
                    raise ValueError("Response is not a primary FITS header")
                return data
    raise ValueError("FITS header exceeds read limit")


def main(source, output, *only):
    raw = (source/"acquisizione-v3.json").read_bytes()
    if sha256(raw).hexdigest() != ACQUISITION:
        raise ValueError("Input receipt differs")
    inputs = [row for row in json.loads(raw)["inputs"] if row["role"] == "science" and (not only or row["referenceId"] in {str(value) for value in only})]

    def fetch(row):
        parts = urlsplit(row["responseURL"])
        if (parts.scheme != "https" or parts.netloc != "irsa.ipac.caltech.edu"
                or not parts.path.startswith("/ibe/data/ztf/products/sci/")
                or not parts.path.endswith("/"+row["path"])):
            raise ValueError("Unexpected input URI")
        url = urlunsplit((parts.scheme,parts.netloc,parts.path,"gzip=false",""))
        try:
            data = header(url)
        except (URLError, TimeoutError) as error:
            return dict(observation=row["referenceId"],error=str(error),url=url)
        out = "header-"+row["referenceId"]+".fits-header"
        with (output/out).open("xb") as writer:
            writer.write(data)
        return dict(observation=row["referenceId"],url=url,file=out,sha256=sha256(data).hexdigest(),bytes=len(data))

    output.mkdir()
    with ThreadPoolExecutor(max_workers=2) as pool:
        report = list(pool.map(fetch, inputs))
    with (output/"header-manifest.json").open("x", encoding="utf-8", newline="\n") as writer:
        json.dump({"sourceAcquisitionSha256":ACQUISITION,"fullScienceHeaders":report},writer,indent=2,sort_keys=True)
        writer.write("\n")


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
