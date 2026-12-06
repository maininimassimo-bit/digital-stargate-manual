"""Acquire only the IRSA calibration products named by the existing science FITS."""
from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
import subprocess
import sys
from urllib.parse import urlencode

HOST = "https://irsa.ipac.caltech.edu"
SEARCH = HOST + "/ibe/search/ztf/products/cal"
PRODUCTS = HOST + "/ibe/data/ztf/products/cal"
MAX_METADATA = 65536


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def get(url, max_bytes, out=None):
    command = ["curl.exe", "--fail", "--silent", "--show-error", "--max-time", "120",
               "--retry", "3", "--retry-delay", "3", "--max-filesize", str(max_bytes)]
    if out is not None:
        command += ["--output", str(out)]
    result = subprocess.run([*command, url], capture_output=True)
    if result.returncode:
        raise ValueError(f"{url}: {result.stderr.decode(errors='replace').strip()}")
    return result.stdout


def main(source, runtime, protocol_path, target):
    sys.path.insert(0, str(runtime))
    from astropy.io import fits
    raw_protocol = protocol_path.read_bytes()
    protocol = json.loads(raw_protocol)
    expected_ids = set(protocol["scienceCalibrationIds"])
    raw = (source / "acquisizione-v3.json").read_bytes()
    require(sha256(raw).hexdigest() == protocol["acquisitionSha256"], "Acquisition differs")
    science = {}
    for row in json.loads(raw)["inputs"]:
        if row["role"] != "science":
            continue
        data = (source / "ritagli" / row["path"]).read_bytes()
        require(sha256(data).hexdigest() == row["sha256"], "Science FITS altered")
        header = fits.getheader(BytesIO(data))
        cid = int(header["CIDHIFLT"])
        require(cid not in science and header["CCDID"] == protocol["ccd"] and header["QID"] == protocol["quadrant"],
                "Unexpected science detector or calibration")
        science[cid] = {"field": row["field"], "referenceId": row["referenceId"], "scienceSha256": row["sha256"]}
    require(set(science) == expected_ids, "Science calibrations differ")
    ids = ",".join(str(item) for item in sorted(expected_ids))
    where = f"ccdid=8 AND qid=1 AND caltype='hifreqflat' AND filtercode='zr' AND cid IN ({ids})"
    query = SEARCH + "?" + urlencode({"WHERE": where, "ct": "csv"})
    raw_metadata = get(query, MAX_METADATA)
    rows = list(csv.DictReader(StringIO(raw_metadata.decode("utf-8-sig"))))
    require(len(rows) == len(expected_ids) and {int(row["cid"]) for row in rows} == expected_ids,
            "Incomplete calibration metadata")
    require(all(row["caltype"] == "hifreqflat" and row["filtercode"] == "zr" and int(row["ccdid"]) == 8
                and int(row["qid"]) == 1 and int(row["ipac_gid"]) == -1 and int(row["nframes"]) >= 2 for row in rows),
            "Wrong calibration scope or visibility metadata")
    intervals = sorted((row["startobsdate"],row["endobsdate"]) for row in rows)
    require(all(left_end < right_start for (_, left_end), (right_start, _) in zip(intervals, intervals[1:])),
            "Overlapping source acquisition intervals")
    target.mkdir(exist_ok=True)
    archive_table = target / "metadata.csv"
    if archive_table.exists():
        require(archive_table.read_bytes() == raw_metadata, "Metadata changed during retry")
    else:
        with archive_table.open("xb") as writer:
            writer.write(raw_metadata)

    def transfer(row):
        date = row["nightdate"]
        require(date.isascii() and len(date) == 8 and date.isdecimal(), "Invalid date")
        filename = f"ztf_{date}_zr_c08_q1_hifreqflat.fits"
        url = f"{PRODUCTS}/{date[:4]}/{date[4:]}/hifreqflat/zr/ccd08/q1/{filename}"
        path = target / filename
        if not path.exists():
            temp = path.with_suffix(".partial")
            require(not temp.exists(), "Existing partial file needs inspection")
            get(url, protocol["maximumBytesPerFile"], temp)
            temp.rename(path)
        content = path.read_bytes()
        with fits.open(BytesIO(content), memmap=False) as stack:
            header = stack[0].header
            require(stack[0].data is not None and stack[0].data.ndim == 2, "Unexpected calibration image")
            dimensions = list(stack[0].data.shape)
            require((header["DBNID"],header["DBRCID"],header["DBFID"],header["NFRAMES"]) ==
                    (int(row["nid"]),int(row["rcid"]),int(row["fid"]),int(row["nframes"])),
                    "Calibration FITS metadata differs")
            for key, column in (("MINOBSDT","startobsdate"),("MAXOBSDT","endobsdate")):
                require(datetime.fromisoformat(header[key]).replace(tzinfo=timezone.utc) ==
                        datetime.fromisoformat(row[column]), "Calibration FITS observation interval differs")
            header_cid = header.get("CID", header.get("CALID"))
            if header_cid is not None:
                require(int(header_cid) == int(row["cid"]), "Calibration FITS CID mismatch")
        result = {"date": date, "calibrationId": int(row["cid"]), "nframes": int(row["nframes"]),
                  "flatObservationIntervalUtc": [row["startobsdate"],row["endobsdate"]], "file": filename,
                  "bytes": len(content), "sha256": sha256(content).hexdigest(), "geometry": dimensions,
                  "fitsCalibrationId": header_cid, "fitsObservingRosterVerified": True, "url": url, **science[int(row["cid"])]}
        print(f"Verified {date} CID {row['cid']} ({len(content)} bytes)", flush=True)
        return result

    with ThreadPoolExecutor(max_workers=2) as executor:
        jobs = {row["nightdate"]: executor.submit(transfer, row) for row in sorted(rows, key=lambda row: row["nightdate"])}
        copies, failures = [], {}
        for date, job in jobs.items():
            try:
                copies.append(job.result())
            except (OSError, ValueError) as error:
                failures[date] = str(error)
    report = {"schema": "BKL046_ZTF_ARCHIVED_PREPROCESSING_FLATS_V1", "protocolSha256": sha256(raw_protocol).hexdigest(),
              "metadataSha256": sha256(raw_metadata).hexdigest(), "calibrations": copies,
              "separateFlatSourceObservationWindows": True, "calibrationsAppliedByOriginalPipeline": True,
              "nativeExecutions": 0, "scientificClosures": 0}
    if failures:
        report["failed"] = failures
        report_name = "acquisizione-flat-parziale.json"
    else:
        report_name = "acquisizione-flat.json"
    with (target / report_name).open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(report, writer, sort_keys=True, indent=2)
        writer.write("\n")


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
