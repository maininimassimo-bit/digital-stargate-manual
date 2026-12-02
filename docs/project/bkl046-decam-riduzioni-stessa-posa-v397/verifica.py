from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from time import monotonic
from urllib.request import Request,urlopen

HERE=Path(__file__).parent
G=HERE.parent/"BKL046-DECam-coppie-g-r-FITS-v324"
PLAN="9195d816060e5c9b258547009ae28d0f49860af5ac7e3a0d4ffcc6e8fd51ac3f"
sys.path.insert(0,str(HERE.parent/"BKL046-ACS-WFC-runtime-7.2.0"))
from astropy.io import fits


def digest(raw):
    return sha256(raw).hexdigest()


def read(path,pin):
    blob=path.read_bytes()
    if digest(blob)!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return blob


def load(path,pin):
    return json.loads(read(path,pin))


def save(path,content):
    with path.open("xb") as file:
        file.write(content)


def fetch(label,url,maxsize,request=None):
    rawfile=HERE/label
    errorfile=HERE/(label+".transport.json")
    if mode=="capture":
        headers={"User-Agent":"DigitalStarGate/BKL046"}
        if request is not None:
            headers["Content-Type"]="application/json"
        try:
            deadline=monotonic()+26
            with urlopen(Request(url,data=request,headers=headers),timeout=11) as reply:
                buffers=[]
                total=0
                while monotonic()<deadline:
                    piece=reply.read(65536)
                    if not piece:
                        break
                    total+=len(piece)
                    if total>maxsize:
                        raise ValueError("RESPONSE_SIZE")
                    buffers.append(piece)
                else:
                    raise TimeoutError("RESPONSE_DEADLINE")
        except (OSError,ValueError) as error:
            save(errorfile,json.dumps(dict(exception=type(error).__name__,http=getattr(error,"code",None))).encode())
        else:
            save(rawfile,b"".join(buffers))
    if errorfile.exists():
        return None,json.loads(errorfile.read_bytes())
    return rawfile.read_bytes(),None


def headers(blob,ccd):
    assert blob.startswith(b"SIMPLE  =") and len(blob)%2880==0
    with fits.HDUList.fromstring(blob,lazy_load_hdus=False) as image:
        assert len(image)==2
        prime,science=image[0].header,image[1].header
        assert image[1].name==ccd
        identity={key:prime[key] for key in ("EXPNUM","OBSID","DATE-OBS","EXPTIME","FILTER","PROCTYPE")}
        delta={key:prime.get(key,science.get(key)) for key in ("PHOTREF","PHOTFLAG","BUNIT","PLVER",
                  "MAGZERO","MAGZPT","MAGZUNC","NPHTMTCH")}
        geometry={key:science[key] for key in ("CCDNUM","NAXIS1","NAXIS2")}
        checksum=[dict(checksum=h.verify_checksum(),datasum=h.verify_datasum()) for h in image]
        assert all(value!=0 for report in checksum for value in report.values())
    return dict(identity=identity,metadata=delta,geometry=geometry,checks=checksum)


def run(pair):
    ccd=pair["ccd"]
    original=tickets[pair["g"]]["sci"]
    base=headers(read(G/original["file"],original["sha256"]),ccd)
    exp=base["identity"]["EXPNUM"]
    images=index["fields"][pair["field"]]["science"][str(exp)]["images"]
    assert sum(row["md5sum"]==original["archiveMd5"] for row in images)==1
    [candidate]=[row for row in images if row["archive_filename"].endswith("_ooi_g_ls9.fits.fz")]
    wanted=candidate["md5sum"]
    assert re.fullmatch("[a-f0-9]{32}",wanted)
    label=str(exp)+"-"+ccd
    payload={"outfields":["md5sum","archive_filename","hdu:hdu_idx","hdu:EXTNAME",
                          "hdu:CCDNUM","hdu:NAXIS1","hdu:NAXIS2"],
             "search":[["instrument","decam"],["proc_type","instcal"],["md5sum",wanted]]}
    request=json.dumps(payload,sort_keys=True,separators=(",",":")).encode()
    file=HERE/(label+".query.json")
    if mode=="capture":
        save(file,request)
    assert file.read_bytes()==request
    index_body,error=fetch(label+".index.json",plan["api"]+"adv_search/find/?rectype=hdu&limit=100",
                           500000,request)
    result=dict(field=pair["field"],ccd=ccd,exposure=exp,original=base,alternateArchiveMd5=wanted,
                indexedAlternateMetadata={key:candidate[key] for key in ("PHOTREF","MAGZERO","MAGZPT","PLVER")})
    if index_body is None:
        return {**result,"status":"INDEX_UNAVAILABLE","transport":error}
    rows=json.loads(index_body)
    assert rows[0]["PARAMETERS"]["json_payload"]==payload
    matching=[row for row in rows[1:] if row.get("hdu:EXTNAME")==ccd and row.get("md5sum")==wanted
              and row.get("archive_filename")==candidate["archive_filename"]]
    if len(matching)!=1:
        return {**result,"status":"CCD_NOT_UNAMBIGUOUS","matchingRows":len(matching),
                "indexSha256":digest(index_body)}
    [match]=matching
    index_num=1+int(match["hdu:hdu_idx"])
    uri=plan["api"]+f"retrieve/{wanted}/?hdus=0,{index_num}"
    body,error=fetch(label+".fits",uri,32*1024**2)
    retried=HERE/(label+".fits.retry")
    if body is None and retried.exists():
        assert (HERE/(label+".retry.url")).read_text(encoding="ascii")==uri
        result["initialTransport"]=error
        body=retried.read_bytes()
        assert len(body)<=32*1024**2
    if body is None:
        return {**result,"status":"CCD_UNAVAILABLE","transport":error,"indexSha256":digest(index_body)}
    alt=headers(body,ccd)
    assert alt["identity"]==base["identity"]
    assert alt["geometry"]==base["geometry"]=={key:int(match["hdu:"+key]) for key in base["geometry"]}
    differences={key:alt["metadata"][key]-base["metadata"][key]
                 for key in ("MAGZERO","MAGZPT") if None not in (alt["metadata"][key],base["metadata"][key])}
    return {**result,"status":"CHECKED","alternate":alt,"zeroPointDifferences":differences,
            "fitsSha256":digest(body),"indexSha256":digest(index_body)}


mode,out=sys.argv[1:]
assert mode in ("capture","replay")
plan=load(HERE/"protocollo.json",PLAN)
tickets=load(G/"acquisizione.json",plan["gInputs"])
index=load(HERE.parent/"BKL046-DECam-catalog-poses-v337/riscontro.json",plan["index"])
pairs=load(G/"riscontro.json",plan["v324"])["pairs"]
with ThreadPoolExecutor(max_workers=4) as pool:
    results=list(pool.map(run,pairs))
result=dict(schema="BKL046_DECAM_SAME_EXPOSURE_REDUCTION_RESULT_V1",planSha256=PLAN,
            pairs=results,pixInsightStarted=False,scientificClosures=0)
save(Path(out),(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+"\n").encode())
for row in results:
    print(row["field"],row["exposure"],row["status"],row.get("zeroPointDifferences"),flush=True)