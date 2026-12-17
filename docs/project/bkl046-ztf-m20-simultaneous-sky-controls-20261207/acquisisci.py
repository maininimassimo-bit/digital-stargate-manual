"""Acquire fixed ZTF science and DQ cutouts for simultaneous CCD controls."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from urllib.parse import urlencode

BASE = "https://irsa.ipac.caltech.edu/ibe/data/ztf/products/sci"


def acquire(plan_path, expected, runtime, directory):
    sys.path.insert(0,str(runtime))
    from astropy.io import fits
    raw = plan_path.read_bytes()
    if sha256(raw).hexdigest()!=expected:
        raise ValueError("Frozen plan differs")
    plan = json.loads(raw)
    tasks = [(row["ccd"],row["cutoutCenter"],exposure,role) for row in plan["selected"] for exposure in row["nights"]
             for role in ("sciimg","mskimg")]
    directory.mkdir(exist_ok=True)

    def transfer(task):
        ccd, (ra,dec), ref, suffix = task
        name = f"ztf_{ref}_000282_zr_c{ccd:02d}_o_q1_{suffix}.fits"
        query = urlencode({"center":f"{ra:.10f},{dec:.10f}","size":"240arcsec","gzip":"false"})
        url = f"{BASE}/{ref[:4]}/{ref[4:8]}/{ref[8:]}/{name}?{query}"
        path = directory/name
        if not path.exists():
            temp = path.with_suffix(".partial")
            if temp.exists():
                raise ValueError("Existing partial file needs inspection")
            result = subprocess.run(["curl.exe","--fail","--silent","--show-error","--retry","1","--retry-delay","2",
                                     "--max-time","25","--max-filesize","5000000","--output",str(temp),url],capture_output=True)
            if result.returncode:
                return dict(ccd=ccd,exposure=ref,role=suffix,unavailable=result.stderr.decode(errors="replace").strip(),url=url)
            temp.rename(path)
        data = path.read_bytes()
        with fits.open(BytesIO(data),memmap=False) as stack:
            header=stack[0].header
            expected_original=f"ztf_{ref}_000282_zr_c{ccd:02d}_o.fits"
            expected_quadrant=(header.get("QID")==1 if suffix=="sciimg" else header.get("AMP_ID")==0)
            if (header.get("CCDID",header.get("CCD_ID"))!=ccd or not expected_quadrant or header["FIELDID"]!=282
                    or header["ORIGNAME"]!=expected_original
                    or stack[0].data is None or stack[0].data.ndim!=2):
                raise ValueError("Cutout identity differs")
        print(f"Verified {ccd:02d} {ref} {suffix}",flush=True)
        return dict(ccd=ccd,exposure=ref,role=suffix,sha256=sha256(data).hexdigest(),bytes=len(data),name=name,url=url)

    with ThreadPoolExecutor(max_workers=3) as pool:
        rows=list(pool.map(transfer,tasks))
    report = dict(schema="BKL046_ZTF_SIMULTANEOUS_SKY_CONTROL_INPUTS_V1",planSha256=expected,cutouts=rows)
    with (directory/"acquisizione.json").open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(report,writer,sort_keys=True,indent=2)
        writer.write("\n")


if __name__=="__main__":
    acquire(Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3]),Path(sys.argv[4]))
