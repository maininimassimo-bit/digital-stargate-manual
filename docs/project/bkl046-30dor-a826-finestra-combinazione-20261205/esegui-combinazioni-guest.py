"""Run five MUSE combinations in sequence after guest-side custody checks."""
import argparse
from hashlib import file_digest,sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

PLUGIN=Path("/usr/lib/x86_64-linux-gnu/cpl/plugins/muse-2.8.7/muse_exp_combine.so")
PLUGIN_SHA="a3ec0729ffacc9ff3221ce2c647484a55d0340920e25d24387704a5d964ceee3"
INGEST_SHA="7bad5ce4974e2b34b4e1842773973257ca4a432b8d91cb0a67e423e2717be4b1"
ESOREX=Path("/usr/bin/esorex")
GUEST=Path("/mnt/dsg-a826-combine")
OPTIONS=["--format=sdpCube","--save=cube,combined","--weight=exptime","--resample=drizzle",
         "--pixfrac=0.6","--ld=1","--crtype=median","--crsigma=10"]
CASES={"all":[1,2,3,4]} | {f"without{i}":[n for n in range(1,5) if n!=i] for i in range(1,5)}
PRODUCTS={"DATACUBE_FINAL.fits","IMAGE_FOV_0001.fits","PIXTABLE_COMBINED.fits"}


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def write(path,record):
    with path.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(record,out,sort_keys=True,indent=2)
        out.write("\n")


def verify_runtime():
    plugin=digest(PLUGIN)
    if plugin!=PLUGIN_SHA:
        raise ValueError("Guest module muse_exp_combine differs")
    fmt="-f="+chr(36)+"{Package}="+chr(36)+"{Version}\n"
    versions=subprocess.check_output(
        ["/usr/bin/dpkg-query","-W",fmt,"esorex","cpl-plugin-muse"],text=True,
    ).splitlines()
    if set(versions)!={"esorex=3.13.6+ds-1","cpl-plugin-muse=2.8.7+dfsg-3"}:
        raise ValueError("Debian recipe versions differ")
    return {"packageVersions":versions,"pluginSha256":plugin,"esoRexSha256":digest(ESOREX)}


def verify_log(path,order):
    log=path.read_text(encoding="utf-8")
    inputs=re.findall(r'Loading pixel table "[^"\r\n]*/(pose-\d{2}\.fits)"',log)
    if inputs!=[f"pose-{number:02}.fits" for number in order]:
        raise ValueError("Recipe log did not bind the intended ordered tables")
    required=[f"{len(order)} tables to be weighted using EXPTIME",
              'method "drizzle" (pixfrac f=0.600,0.600,0.600, loop distance ld=1)',
              "Using median statistics (10.000 sigma level) for cosmic-ray rejection"]
    if any(fragment not in log for fragment in required):
        raise ValueError("Recipe log is missing an effective combine parameter")
    if re.search(r"\[\s*ERROR\s*\]",log):
        raise ValueError("Recipe log reports an error")


def run_cases(inputs,results,runtime,receipt_sha):
    results.mkdir()
    reports={}
    env={**os.environ,"LC_ALL":"C","OMP_NUM_THREADS":"2"}
    env.pop("MUSE_COLLAPSE_PIXTABLE",None)
    for name,order in CASES.items():
        dest=results/name
        dest.mkdir()
        log=dest/"execution.log"
        command=[str(ESOREX),"--time","--suppress-prefix",f"--output-dir={dest}",
                 "muse_exp_combine",*OPTIONS,str(inputs/f"{name}.sof")]
        start=time.monotonic()
        with log.open("xb") as output:
            result=subprocess.run(command,cwd=dest,env=env,stdout=output,stderr=subprocess.STDOUT)
        elapsed=time.monotonic()-start
        if result.returncode:
            raise RuntimeError(f"{name}: EsoRex exited {result.returncode}")
        verify_log(log,order)
        found={path.name for path in dest.glob("*.fits")}
        if found!=PRODUCTS:
            raise ValueError(f"{name}: incomplete or unexpected FITS output {sorted(found)}")
        products={}
        for leaf in sorted(found):
            path=dest/leaf
            length=path.stat().st_size
            if length<2880 or length%2880:
                raise ValueError(f"{name}: incomplete FITS framing for {leaf}")
            products[leaf]={"bytes":length,"sha256":digest(path)}
        reports[name]={"tableOrder":order,"products":products,"executionLogSha256":digest(log),
                       "elapsedSeconds":elapsed,"exitCode":0}
        write(dest/"riscontro-ricetta.json",reports[name])
        print(f"DSG_A826_COMBINE_CASE_OK {name}",flush=True)
    evidence={"guestReadbackReceiptSha256":receipt_sha,"runtime":runtime,"cases":reports,
              "combineExecuted":True,"scientificEquivalenceVerified":False}
    write(results/"riscontro-combinazione.json",evidence)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt",type=Path)
    parser.add_argument("receipt_sha256")
    parser.add_argument("archive",type=Path)
    args=parser.parse_args()
    inputs,results=(GUEST/leaf for leaf in ("inputs","results"))
    if not GUEST.is_mount() or inputs.exists() or results.exists():
        raise ValueError("Use a fresh dedicated filesystem mounted in the guest")
    runtime=verify_runtime()
    receiver=Path(__file__).with_name("ricevi-ingressi-combinazione.py")
    if digest(receiver)!=INGEST_SHA:
        raise ValueError("Guest shipment verifier differs")
    subprocess.run([sys.executable,"-I","-S","-B",str(receiver),str(args.receipt),
                    args.receipt_sha256,str(args.archive),str(inputs)],check=True)
    proof=(inputs/"ricezione-combinazione.json").read_bytes()
    receipt=json.loads(proof)
    if (receipt["inputReceiptSha256"]!=args.receipt_sha256 or receipt["verifiedMembers"]!=14
        or receipt["cases"]!=CASES or receipt["combineExecuted"] is not False):
        raise ValueError("Unexpected receiver evidence")
    run_cases(inputs,results,runtime,sha256(proof).hexdigest())


if __name__=="__main__":
    main()