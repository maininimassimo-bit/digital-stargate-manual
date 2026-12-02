from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys
import warnings

HERE=Path(__file__).parent
PLAN="ea497f1c330aedf8618c603e2d3cc0a5b0356de1f0253ac3234ad5c651185496"
P=HERE.parent/"BKL046-DECam-riduzioni-stessa-posa-v397"
A=HERE.parent/"BKL046-DECam-cromatico-g-r-v325"


def raw(path,pin):
    blob=path.read_bytes()
    if sha256(blob).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return blob


def load(path,pin):
    return json.loads(raw(path,pin))


def save(path,data):
    with path.open("xb") as file:
        file.write(data)


mode,out=sys.argv[1:]
assert mode in ("capture","replay")
plan=load(HERE/"protocollo.json",PLAN)
v397=load(P/"riscontro-definitivo.json",plan["v397"])
api_src=raw(P/"verifica.py",plan["v397Code"]).decode()
api_prefix=api_src.split('mode,out=sys.argv[1:]')[0]
api={"__file__":str(P/"verifica.py"),"__name__":"pinned_fetch_v397"}
exec(compile(api_prefix,str(P/"verifica.py"),"exec"),api)
api.update(HERE=HERE,mode=mode)
pic={"__file__":str(A/"misura.py"),"__name__":"pinned_photometry_v325"}
exec(compile(raw(A/"misura.py",plan["v325Code"]),str(A/"misura.py"),"exec"),pic)
np=pic["np"]
fits=pic["fits"]
from astropy.wcs import WCS

old=load(A/"protocollo.json",plan["v325Plan"])
old_phot=load(A/"riscontro.json",plan["v325"])
images=load(pic["G"]/"acquisizione.json",old["gInputsSha256"])
qual=load(pic["G"]/"riscontro.json",old["qualificationSha256"])
coords=load(pic["GAIA"]/"riscontro.json",plan["gaia"])
pairs=load(HERE.parent/"BKL046-DECam-SkyMapper-doppia-banda-v392/riscontro.json",plan["v392"])
POSITIONS={f["field"]:{item["sourceId"]:item["worldDeg"] for item in f["matches"] if item.get("strictSubset")}
           for f in coords["fields"]}
COHORT={field["field"]:sorted(field["matches"]) for field in pairs["fields"]}
URL="https://astroarchive.noirlab.edu/api/"


def acquire_mask(item):
    exp,ccd=item["exposure"],item["ccd"]
    label=f"{exp}-{ccd}"
    path=HERE.parent/"BKL046-DECam-catalog-poses-v337"/f"exp-{exp}.indexed-reply.json"
    products=load(path,plan["files"][str(exp)])
    [mask]=[row for row in products[1:] if row.get("archive_filename","").endswith("_ood_g_ls9.fits.fz")]
    [sci]=[row for row in products[1:] if row.get("md5sum")==item["alternateArchiveMd5"]]
    assert mask["archive_filename"]==sci["archive_filename"].replace("_ooi_","_ood_")
    sha=mask["md5sum"]
    query=dict(outfields=["md5sum","archive_filename","hdu:hdu_idx","hdu:EXTNAME","hdu:CCDNUM","hdu:NAXIS1","hdu:NAXIS2"],
               search=[["instrument","decam"],["proc_type","instcal"],["md5sum",sha]])
    data=json.dumps(query,sort_keys=True,separators=(",",":")).encode()
    qfile=HERE/(label+".query.json")
    if mode=="capture":
        save(qfile,data)
    assert qfile.read_bytes()==data
    rawindex,error=api["fetch"](label+".index.json",URL+"adv_search/find/?rectype=hdu&limit=100",500000,data)
    if error:
        return None,dict(status="INDEX_UNAVAILABLE",error=error)
    rows=json.loads(rawindex)
    assert rows[0]["PARAMETERS"]["json_payload"]==query
    [index]=[row for row in rows[1:] if row.get("hdu:EXTNAME")==ccd and row.get("md5sum")==sha and
             row.get("archive_filename")==mask["archive_filename"]]
    hdu=1+int(index["hdu:hdu_idx"])
    body,error=api["fetch"](label+".dq.fits",URL+f"retrieve/{sha}/?hdus=0,{hdu}",4*1024**2)
    if error:
        return None,dict(status="DQ_UNAVAILABLE",error=error)
    header=api["headers"](body,ccd)
    assert header["identity"]==item["alternate"]["identity"]
    assert header["geometry"]==item["alternate"]["geometry"]=={k:int(index["hdu:"+k]) for k in header["geometry"]}
    assert header["metadata"]["PLVER"]==item["alternate"]["metadata"]["PLVER"]
    return body,dict(status="CHECKED",archiveMd5=sha,sha256=sha256(body).hexdigest(),
                     indexSha256=sha256(rawindex).hexdigest(),checksum=header["checks"])


def run(item):
    exp,field,ccd=item["exposure"],item["field"],item["ccd"]
    label=f"{exp}-{ccd}"
    dq_body,outcome=acquire_mask(item)
    result=dict(field=field,ccd=ccd,exposure=exp,mask=outcome)
    if dq_body is None:
        return result
    paths=(P/(label+".fits"),P/(label+".fits.retry"))
    [alt_path]=[path for path in paths if path.exists()]
    alt=raw(alt_path,item["fitsSha256"])
    [qrow]=[row for row in qual["pairs"] if (row["field"],row["ccd"])==(field,ccd)]
    [orow]=[row for row in old_phot["pairs"] if (row["field"],row["ccd"])==(field,ccd)]
    reference={row["sourceId"]:row for row in orow["stars"]}
    original_xy={row["sourceId"]:row["g"]["xy"] for row in qrow["stars"] if row["bothValid"]}
    stars=COHORT[field]
    world=[POSITIONS[field][sid] for sid in stars]
    with ExitStack() as stack:
        original=pic["image"](stack,pic["G"],images[qrow["g"]],ccd)
        image=stack.enter_context(fits.HDUList.fromstring(alt))
        mask=stack.enter_context(fits.HDUList.fromstring(dq_body))
        sci,dq=image[ccd],mask[ccd]
        sat=min(sci.header[key] for key in ("SATURATA","SATURATB"))
        assert sat>0 and sci.shape==dq.shape
        native=(sci.data,dq.data,sat,{})
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            wcs=WCS(sci.header).celestial
            projection=wcs.all_world2pix(world,0)
            if "CTYPE1" in dq.header and "CTYPE2" in dq.header:
                dqwcs=WCS(dq.header).celestial
                dq_projection=dqwcs.all_world2pix(world,0)
                assert np.allclose(projection,dq_projection,atol=.01,rtol=0)
                dq_wcs="agreesWithin0.01Pixel"
            else:
                dq_wcs="noSeparateCoordinateSolution"
        records=[]
        for sid,xy in zip(stars,projection,strict=True):
            original_result,_=pic["evaluate"](original,original_xy[sid],old)
            base=original_result["fixed-0"]["instrumentalMag5"]
            expected=reference[sid]["estimators"]["g"]["fixed-0"]["instrumentalMag5"]
            assert abs(base-expected)<1e-12
            motion=float(np.linalg.norm(xy-np.array(original_xy[sid])))
            if not np.isfinite(motion) or motion>2:
                records.append(dict(source=sid,status="projectionMismatch"))
                continue
            alternate,_=pic["evaluate"](native,xy,old)
            shifts={est:row["instrumentalMag5"]-original_result[est]["instrumentalMag5"]
                    for est,row in alternate.items() if "instrumentalMag5" in row and
                    "instrumentalMag5" in original_result.get(est,{})}
            records.append(dict(source=sid,positionDifferencePixels=motion,methodShifts=shifts,
                                status="CHECKED" if "fixed-0" in shifts else "qualityAbstention"))
    fixed=[row["methodShifts"]["fixed-0"] for row in records if row["status"]=="CHECKED"]
    offset=item["zeroPointDifferences"].get("MAGZERO")
    result.update(dqWcs=dq_wcs,wcsWarningTypes=sorted({w.category.__name__ for w in caught}),stars=records,
                  checked=len(fixed),instrumentalMedian=median(fixed) if fixed else None,
                  calibratedMedian=median(fixed)+offset if fixed and offset is not None else None)
    return result


assert len(v397["pairs"])==4 and all(item["status"]=="CHECKED" for item in v397["pairs"])
with ThreadPoolExecutor(max_workers=4) as pool:
    rows=list(pool.map(run,v397["pairs"]))
result=dict(schema="BKL046_DECAM_SAME_EXPOSURE_FLUX_CONTROL_RESULT_V1",planSha256=PLAN,
            pairs=rows,nativeStarted=False,gainApplied=False,scientificClosures=0)
save(Path(out),(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+"\n").encode())
for row in rows:
    print(row["field"],row["exposure"],row["mask"]["status"],row.get("checked"),
          row.get("instrumentalMedian"),row.get("calibratedMedian"),flush=True)