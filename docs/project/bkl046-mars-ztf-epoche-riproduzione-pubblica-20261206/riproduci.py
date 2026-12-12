"""Reproduce the ZTF epoch reports from public code, manifests and science inputs."""
from concurrent.futures import ThreadPoolExecutor
import base64
from hashlib import sha1,sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import time
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request,urlopen
import warnings

from astropy.wcs import FITSFixedWarning


REPO="maininimassimo-bit/digital-stargate-manual"
HEAD="a63a23b54fa2836d61cd9a687875e6117415059b"
EPOCHS="BKL046-MARS-ZTF-epoche-controllo-20261206"
BASELINE="BKL046-MARS-ZTF-coppia-continua-v1-input"
APERTURES="BKL046-MARS-ZTF-XP-fotometria-appaiata-20261204"
PROVENANCE="bkl046-mars-ztf-epoche-riproduzione-pubblica-20261206"
EPOCH_FILES=("epoche.json","misura-ripetibilita.py","ripetibilita.json","misura-fondo.py","riassumi-fondo.py",
             "fondo-sintesi.json","inietta-gradienti.py","gradienti.json")
STAR_PIN="64d92648664782380b8f6808d0218b9790baedd604b8df81068a92f5d9633eef"
REFERENCE_PIN="be9bcac4eea9199b6eb472b084b65e7f3b48e24eba862e6eb6a6cd50160c3e51"


def load(path,pin=None):
    raw=path.read_bytes()
    if pin:
        assert sha256(raw).hexdigest()==pin,path
    return json.loads(raw)


def git_job(gh,src,dest):
    api_path = f"repos/{REPO}/contents/{src}?ref={HEAD}"
    if gh == "-":
        request = Request(f"https://api.github.com/{api_path}", headers={
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "DSG-ZTF-replay",
        })
        with urlopen(request, timeout=30) as reply:
            assert urlsplit(reply.geturl()).hostname == "api.github.com"
            raw = reply.read(2*1024**2)
    else:
        raw = subprocess.check_output([gh,"api",api_path],timeout=30)
    obj=json.loads(raw)
    content=base64.b64decode(obj["content"])
    blob=sha1(f"blob {len(content)}\0".encode()+content).hexdigest()
    assert (obj["path"],obj["size"],obj["sha"])==(src,len(content),blob)
    dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open("xb") as file:
        file.write(content)
    return dict(path=src,sha256=sha256(content).hexdigest(),gitBlob=blob,bytes=len(content))


def science_job(url,dest,digest,size,archive=None,cache=None,curl=None):
    parsed=urlsplit(url)
    assert (parsed.scheme,parsed.hostname)==("https","irsa.ipac.caltech.edu")
    assert 0<size<65*1024**2
    origin = "IRSA"
    if archive is not None:
        raw = archive.read_bytes()
        origin = "verified_local_copy"
    elif cache is not None and cache.is_file():
        raw = cache.read_bytes()
        origin = "verified_download_cache"
    else:
        if curl is not None:
            result = subprocess.run(
                [curl, "--silent", "--show-error", "--fail", "--proto", "=https",
                 "--max-time", "50", "--max-filesize", str(size), "--", url],
                capture_output=True, timeout=55)
            if result.returncode == 0:
                raw = result.stdout
            else:
                print("curl fallback", dest.name, result.returncode, flush=True)
                raw = None
        else:
            raw = None
        if raw is None:
            routes = [(url, size)]
            if "?" not in url:
                routes.extend([(url + "?", min(size, 2880)), (url + "?", size)])
            else:
                target, query = url.split("?", 1)
                swapped = target + "?" + "&".join(sorted(query.split("&"), key=lambda arg: not arg.startswith("size=")))
                routes = [(url, None), (swapped, size), (swapped, None), (url, size)] * 2
            for attempt, (address, count) in enumerate(routes):
                try:
                    headers = {} if count is None else {"Range": f"bytes=0-{count-1}", "Accept-Encoding": "identity"}
                    request = Request(address, headers=headers)
                    with urlopen(request, timeout=30) as response:
                        assert urlsplit(response.geturl()).hostname == parsed.hostname
                        raw = response.read(size+1)
                    if len(raw) != size and count is not None and count < size:
                        continue
                    break
                except OSError as exc:
                    if attempt == len(routes)-1 or (isinstance(exc, HTTPError) and exc.code not in (429, 500, 502, 503, 504)):
                        raise RuntimeError(f"{dest.name}: {exc}") from exc
                    time.sleep(min(2**attempt, 10))
    assert len(raw)==size and raw.startswith(b"SIMPLE  =") and sha256(raw).hexdigest()==digest,dest.name
    if cache is not None and origin == "IRSA":
        cache.parent.mkdir(parents=True,exist_ok=True)
        with cache.open("xb") as file:
            file.write(raw)
    dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open("xb") as file:
        file.write(raw)
    print(origin, dest.name, flush=True)
    return dict(name=dest.name,source=url,origin=origin,sha256=digest,bytes=len(raw))


def downloaded_files(base,evidence,references):
    for field,items in references["fields"].items():
        for role,ending in (("science","sci"),("mask","dq")):
            item=items[role]
            yield item["uri"],base/BASELINE/f"{field}-{ending}.fits",item["sha256"],item["byteLength"]
    m20={row[key] for row in evidence["fields"]["M20"]["products"] for key in ("image","mask")}
    for item in evidence["publicFits"]:
        region="ritagli-m20" if item["name"] in m20 else "ritagli"
        yield item["url"],base/EPOCHS/region/item["name"],item["sha256"],item["bytes"]


def stellar(base, evidence, roster):
    root=base/EPOCHS
    engine=runpy.run_path(str(root/"misura-ripetibilita.py"))
    apertures=runpy.run_path(str(base/APERTURES/"misura.py"))
    pins={r["name"]:r["sha256"] for r in evidence["publicFits"]}
    assert roster["sourceOriginalZipSha256"]==engine["PINS"]["stars"]
    assert sha256((base/APERTURES/"misura.py").read_bytes()).hexdigest()==engine["PINS"]["apertures"]
    fields=[]
    for field,info in evidence["fields"].items():
        science=engine["check"](base/BASELINE/f"{field}-sci.fits",info["reference"]["sourceFitsSha256"])
        dq=engine["check"](base/BASELINE/f"{field}-dq.fits",engine["PINS"][f"{field}-dq.fits"])
        ref=engine["read_epoch"](science,dq)
        incoming=root/("ritagli" if field=="Orion" else "ritagli-m20")
        controls=[]
        for item in info["products"]:
            epoch=engine["read_epoch"](*(engine["check"](incoming/i,pins[i]) for i in (item["image"],item["mask"])))
            controls.append(engine["compare"](ref,epoch,roster["fields"][field],apertures))
        fields.append(dict(field=field,originalArchiveInfoBits=info["reference"]["catalogueInfoBits"],controls=controls))
    return dict(schema="BKL046_MARS_ZTF_REAL_EPOCH_STELLAR_REPEATABILITY_V1",pins=engine["PINS"],
                pairedOnRelativeDetectorStamps=True,psfHomogenized=False,nativePixInsightExecution=False,
                registrationComparedInHeldOutDetectorSectors=True,approvalLimitsEstablished=False,fields=fields)


def main(gh,output,archive=None,cache=None,curl=None):
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    with tempfile.TemporaryDirectory(prefix="ztf-public-",dir=output.parent) as tmp:
        base=Path(tmp)
        local=base/EPOCHS
        pairs=[(f"{EPOCHS.lower()}/{name}",local/name) for name in EPOCH_FILES]
        pairs.extend((f"{PROVENANCE}/{name}",base/name) for name in ("stelle.json","riferimenti.json"))
        pairs.append((f"{PROVENANCE}/aperture.py",base/APERTURES/"misura.py"))
        with ThreadPoolExecutor(max_workers=3) as pool:
            code=list(pool.map(lambda p:git_job(gh,"docs/project/"+p[0],p[1]),pairs))
        evidence=load(local/"epoche.json")
        roster=load(base/"stelle.json",STAR_PIN)
        original=load(base/"riferimenti.json",REFERENCE_PIN)
        jobs=list(downloaded_files(base,evidence,original))
        assert len(jobs)==16
        def acquire(job):
            relative = job[1].relative_to(base)
            return science_job(*job, None if archive is None else archive/relative,
                               None if cache is None else cache/relative,curl)
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(acquire, job) for job in jobs]
            assets = [future.result() for future in futures]
        comparison=stellar(base,evidence,roster)
        calculated=(json.dumps(comparison,separators=(",",":"),allow_nan=False)+"\n").encode()
        receipt=[]
        def record(name,value,expected):
            assert value==expected.read_bytes(),name
            result=dict(report=name,sha256=sha256(value).hexdigest(),bytes=len(value))
            receipt.append(result)
            print("EXACT",name,flush=True)
        record("ripetibilita.json",calculated,local/"ripetibilita.json")
        background=local/"generated-fondo.json"
        subprocess.run([sys.executable,"-B",str(local/"misura-fondo.py"),str(base),str(local),str(background)],
                       check=True,timeout=240)
        full_hash=load(local/"fondo-sintesi.json")["fullReportSha256"]
        full=background.read_bytes()
        assert sha256(full).hexdigest()==full_hash
        receipt.append(dict(report="fondo.json",sha256=full_hash,bytes=len(full),comparison="published_hash"))
        print("EXACT fondo.json (published hash)",flush=True)
        reduced=local/"generated-sintesi.json"
        subprocess.run([sys.executable,"-B",str(local/"riassumi-fondo.py"),str(background),str(reduced)],check=True,timeout=20)
        record("fondo-sintesi.json",reduced.read_bytes(),local/"fondo-sintesi.json")
        injected=local/"generated-gradienti.json"
        subprocess.run([sys.executable,"-B",str(local/"inietta-gradienti.py"),str(base),str(local),str(injected)],
                       check=True,timeout=240)
        record("gradienti.json",injected.read_bytes(),local/"gradienti.json")
    out=dict(schema="BKL046_MARS_ZTF_REAL_EPOCH_PUBLIC_REPLAY_V1",sourceCommit=HEAD,
             githubFiles=code,fitsVerified=assets,replayedReports=receipt,
             existingScienceArchiveUsed=archive is not None,pinnedPublicMinimalRosterUsed=True,
             originalCatalogueSelectionReplayed=False,nativePixInsightExecution=False,scientificClosuresAdded=0)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(out,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gh", help="Path to GitHub CLI, or - for the public REST API")
    parser.add_argument("output", type=Path)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--download-cache", type=Path, help="Cache verified downloads across retries")
    source.add_argument("--verified-archive", type=Path, help="Reuse local FITS after checking every public pin")
    parser.add_argument("--curl", help="Path to curl executable to try before urllib")
    args = parser.parse_args()
    main(args.gh, args.output, args.verified_archive, args.download_cache, args.curl)
