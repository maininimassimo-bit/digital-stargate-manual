"""Acquire public instrumental-calibration logs for the existing M20 cohort."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

BASE = "https://irsa.ipac.caltech.edu/ibe/data/ztf/products/sci"
PLAN = "22d4d6bb53d0d2459a9f8558c6601e90e8d816fe317e6498435948734164fea3"


def run(plan_file, directory):
    raw=plan_file.read_bytes()
    if sha256(raw).hexdigest()!=PLAN:
        raise ValueError("Unexpected control selection")
    plan=json.loads(raw)
    tasks=[(ccd,ref) for ccd in [8]+[row["ccd"] for row in plan["selected"]]
           for ref in plan["targetNights"]]
    directory.mkdir(exist_ok=True)

    def transfer(task):
        ccd,ref=task
        stem=f"ztf_{ref}_000282_zr_c{ccd:02d}_o_q1"
        name=stem+"_sciimlog.txt"
        url=f"{BASE}/{ref[:4]}/{ref[4:8]}/{ref[8:]}/{name}"
        path=directory/name
        if not path.exists():
            result=subprocess.run(["curl.exe","--fail","--silent","--show-error","--retry","1","--retry-delay","2",
                                   "--max-time","20","--max-filesize","1000000",url],capture_output=True)
            if result.returncode:
                return dict(ccd=ccd,exposure=ref,unavailable=result.stderr.decode(errors="replace").strip(),url=url)
            raw=result.stdout
            if (f"/{stem}.fits".encode() not in raw or b"inpquadimg" not in raw
                    or b"global image median of good pixels" not in raw):
                raise ValueError("Log provenance or stage differs")
            with path.open("xb") as writer:
                writer.write(raw)
        raw=path.read_bytes()
        print(f"Verified pipeline log CCD {ccd}: {ref}",flush=True)
        return dict(ccd=ccd,exposure=ref,url=url,file=name,sha256=sha256(raw).hexdigest(),bytes=len(raw))

    with ThreadPoolExecutor(max_workers=3) as pool:
        items=list(pool.map(transfer,tasks))
    report=dict(schema="BKL046_ZTF_PIPELINE_LOG_ROSTER_V1",selectedPlanSha256=PLAN,items=items)
    with (directory/"acquisizione-log.json").open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(report,writer,sort_keys=True,indent=2)
        writer.write("\n")


if __name__=="__main__":
    run(Path(sys.argv[1]),Path(sys.argv[2]))
