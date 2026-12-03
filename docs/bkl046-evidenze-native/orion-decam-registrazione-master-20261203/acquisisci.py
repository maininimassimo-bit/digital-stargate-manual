from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import sys
from urllib.request import Request,urlopen


API="https://astroarchive.noirlab.edu/api"


def retrieve(url, maximum, body=None):
    req=Request(url,data=None if body is None else json.dumps(body).encode("utf-8"),
                headers={"Content-Type":"application/json"} if body else {})
    with urlopen(req, timeout=30) as reply:
        raw=reply.read(maximum+1)
    if not raw or len(raw)>maximum:
        raise ValueError(f"Oversize response {url}")
    return raw


def catalogue(kind,fields,search):
    body=dict(outfields=fields,search=search)
    url=f"{API}/adv_search/find/?rectype={kind}&limit=300"
    raw=retrieve(url,2*1024*1024,body)
    rows=json.loads(raw)
    if rows[0]["PARAMETERS"]["json_payload"]!=body or len(rows)>=301:
        raise ValueError("Truncated or mismatched catalogue response")
    return raw,rows[1:]


def main():
    directory,runtime,masters=map(Path,sys.argv[1:])
    sys.path.insert(0,str(runtime))
    from astropy.io import fits

    master_report=(masters/"master-verificati.json").read_bytes()
    master_pin="1e9e41fefc22b2d8888ade3072d6224e65fe853053a6224d1a6ee628059a3272"
    if sha256(master_report).hexdigest()!=master_pin:
        raise ValueError("Calibration master report differs")
    captures={}
    exposure_specs=[]
    for master in json.loads(master_report)["assets"]:
        label=master["label"]
        data=(masters/master["file"]).read_bytes()
        if sha256(data).hexdigest()!=master["sha256"]:
            raise ValueError("Calibration master differs")
        with fits.open(BytesIO(data),lazy_load_hdus=False) as ff:
            history={}
            for ccd,series in (("N5",36),("N17",48)):
                h="\n".join(ff[ccd].header["HISTORY"])
                entries=re.findall(r"^  [^\s]+-(\d{12})_"+str(series)+r"\.fits$",h,re.M)
                history[ccd]=entries
            if history["N5"]!=history["N17"] or len(set(history["N5"]))!=len(history["N5"]):
                raise ValueError("Master detector input histories differ")
            candidates=history["N5"]
        bias=label.endswith("BIASFIL")
        n=10 if bias else 2
        if len(candidates)<n:
            raise ValueError("Too few constituent exposures")
        indices=[i*(len(candidates)-1)//(n-1) for i in range(n)]
        selected=[candidates[i] for i in indices]
        dates={f"20{v[:2]}-{v[2:4]}-{v[4:6]}" for v in candidates}
        if len(dates)!=1:
            raise ValueError("Multiple nights in this master")
        day,=dates
        kind="zero" if bias else "dome flat"
        raw,rows=catalogue("file",["md5sum","archive_filename","dateobs_center","obs_type","proc_type","ifilter"],
                            [["instrument","decam"],["proc_type","raw"],["obs_type",kind],["caldat",day,day]])
        (directory/(label+"-catalogo.json")).write_bytes(raw)
        captures[label]=dict(historyMembers=candidates,selected=selected,night=day,obsType=kind,
                            catalogueSha256=sha256(raw).hexdigest())
        for token in selected:
            suffix=token[:6]+"_"+token[6:]
            found,=[r for r in rows if re.search(r"/c4d_"+suffix+r"_[zf]ri\.fits\.fz$",r["archive_filename"])]
            if found["obs_type"]!=kind or (not bias and found["ifilter"].split()[0]!="r"):
                raise ValueError("Unexpected calibration lamp or file type")
            exposure_specs.append((label,token,found))

    def capture(item):
        label,token,source=item
        key=source["md5sum"]
        raw_index,rows=catalogue("hdu",["md5sum","hdu:hdu_idx","hdu:EXTNAME","hdu:CCDNUM"],
                               [["instrument","decam"],["proc_type","raw"],["md5sum",key]])
        indices=sorted(int(r["hdu:hdu_idx"])+1 for r in rows if r["hdu:EXTNAME"] in ("N5","N17"))
        if len(indices)!=2:
            raise ValueError("Two CCDs required")
        url=f"{API}/retrieve/{key}/?hdus=0,"+",".join(map(str,indices))
        raw=retrieve(url,55*1024*1024)
        checks=[]
        with fits.open(BytesIO(raw),disable_image_compression=True) as stored:
            if len(stored)!=3:
                raise ValueError("Transport did not select two CCDs")
            for hdu in stored:
                verified={}
                for name,validator in (("CHECKSUM",hdu.verify_checksum),("DATASUM",hdu.verify_datasum)):
                    if name in hdu.header:
                        verified[name]=validator()
                if any(v!=1 for v in verified.values()):
                    raise ValueError("Constituent file checksum mismatch")
                checks.append(verified)
        with fits.open(BytesIO(raw)) as f:
            if {(h.name,h.header["CCDNUM"]) for h in f[1:]}!={("N5",36),("N17",48)}:
                raise ValueError("Different master CCD")
            primary=f[0].header
            obs=primary["DATE-OBS"]
            stamp=re.sub(r"\D","",obs)[2:14]
            if token!=stamp:
                raise ValueError(f"Different calibration exposure {token} {stamp}")
        filename=f"{label}-{token}.fits"
        r=dict(master=label,historyToken=token,archiveMd5=key,file=filename,bytes=len(raw),
               sha256=sha256(raw).hexdigest(),source=url,checks=checks,indexSha256=sha256(raw_index).hexdigest())
        with (directory/filename).open("xb") as file:
            file.write(raw)
        with (directory/(filename+".hdu.json")).open("xb") as file:
            file.write(raw_index)
        return r

    with ThreadPoolExecutor(max_workers=4) as executor:
        results=list(executor.map(capture,exposure_specs))
    with (directory/"ingressi.json").open("x", encoding="utf-8",newline="\n") as out:
        json.dump(dict(masterReportSha256=master_pin,masters=captures,rawConstituents=results,
                       physicalCcds={"N5":36,"N17":48}),out,indent=2,allow_nan=False)
        out.write("\n")
    print(len(results),sum(r["bytes"] for r in results))


if __name__=="__main__":
    main()

