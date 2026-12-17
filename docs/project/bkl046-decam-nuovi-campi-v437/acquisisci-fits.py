from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


HERE = Path(__file__).parent
HDU_PIN = "c6001f1b36fb7340847538db0c3b06935848cc57d5ae5a4232c9e6acef194560"
TARGET = Path(r"U:\coordinatore-r4-bkl046\BKL046-DECam-NGC7793-FITS-v437")
CCD = {"N4", "N12", "S4", "S12"}
CAP = 180 * 1024**2
sys.path.insert(0, str(HERE.parent / "BKL046-ACS-WFC-runtime-7.2.0"))
from astropy.io import fits


def main(mode, destination):
    assert mode in ("capture", "replay")
    raw = (HERE / "riscontro-hdu.json").read_bytes()
    assert sha256(raw).hexdigest() == HDU_PIN
    record, = json.loads(raw)["metadata"]
    assert record["criterionMet"] is True and set(record["indexed"]) == CCD
    assert record["pair"]["field"] == "NGC7793"
    if mode == "capture":
        TARGET.mkdir(exist_ok=True)

    def verify(job):
        band, kind = job
        entry = record["pair"][band]
        archived = entry[kind]
        ccds = {ccd: row[band][kind] for ccd, row in record["indexed"].items()}
        hdus = [0] + sorted(1+int(row["hdu_idx"]) for row in ccds.values())
        uri = f"https://astroarchive.noirlab.edu/api/retrieve/{archived['md5sum']}/?hdus=" + ",".join(map(str, hdus))
        path = TARGET / f"{entry['visit']}-{kind}.fits"
        if mode == "capture" and not path.exists():
            part = path.with_suffix(".partial")
            with part.open("xb") as file:
                try:
                    with urlopen(Request(uri, headers={"User-Agent": "DigitalStarGate/BKL046"}), timeout=55) as reply:
                        url = urlsplit(reply.url)
                        assert url.scheme == "https" and url.hostname == "astroarchive.noirlab.edu"
                        assert reply.status == 200
                        length = 0
                        while block := reply.read(1024**2):
                            if length == 0:
                                assert block.startswith(b"SIMPLE  =")
                            length += len(block)
                            assert length <= CAP
                            file.write(block)
                    assert length and length % 2880 == 0
                finally:
                    file.flush()
            part.rename(path)
        size = path.stat().st_size
        assert 0 < size <= CAP and size % 2880 == 0
        with path.open("rb") as file:
            pin = file_digest(file, "sha256").hexdigest()
        with fits.open(path, lazy_load_hdus=False, memmap=True) as hdus_file:
            assert len(hdus_file) == 5 and {row.name for row in hdus_file[1:]} == CCD
            for name, row in ccds.items():
                header = hdus_file[name].header
                assert all(header[key] == row[key] for key in ("CCDNUM", "NAXIS1", "NAXIS2"))
            head = hdus_file[0].header
            identity = {key: head[key] for key in ("EXPNUM", "DATE-OBS", "OBSID", "FILTER", "EXPTIME", "PROCTYPE", "PLVER")}
            assert identity["FILTER"] == archived["ifilter"] and identity["EXPTIME"] == archived["exposure"]
        info = {"file": path.name, "archiveProductMd5": archived["md5sum"], "requestedHdus": hdus,
                "bytes": size, "sha256": pin, "identity": identity}
        return f"{band}-{kind}", info

    jobs = [(band, kind) for band in ("g", "r") for kind in ("sci", "dq")]
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = dict(pool.map(verify, jobs))
    for band in ("g", "r"):
        assert results[band+"-sci"]["identity"] == results[band+"-dq"]["identity"]
    result = {"schema": "BKL046_DECAM_PROSPECTIVE_FITS_V1", "hduResultSha256": HDU_PIN,
              "files": results, "headersVerified": True, "pixelValuesEvaluated": False,
              "scientificClosures": 0}
    with Path(destination).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main(*sys.argv[1:])

