"""Verify the wider archive products and sky support of a reserved CCD08 sample."""
import ast
from collections import Counter
import gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS


def digest(raw):
    return sha256(raw).hexdigest()


def read(path,sha):
    raw=path.read_bytes()
    if digest(raw)!=sha:
        raise ValueError(f"SOURCE_PIN: {path.name}")
    return raw


def extract(path,raw,name,**scope):
    tree=ast.parse(raw.decode())
    node,=[item for item in tree.body if isinstance(item,ast.FunctionDef) and item.name==name]
    exec(compile(ast.Module(body=[node],type_ignores=[]),str(path),"exec"),scope)
    return scope[name]


def image(raw):
    if raw.startswith(b"\x1f\x8b"):
        raw=gzip.decompress(raw)
    with fits.open(BytesIO(raw),memmap=False) as ff:
        ff.verify("exception")
        data,hdr=ff[0].data,ff[0].header
        assert data.ndim==2
        return data,hdr


def main(root,output,support,observer,targets,core,archive,donor):
    pins=json.loads((root/"fonti.json").read_bytes())
    raw={name:read(path,pins[name]) for name,path in
         (("support",support),("observer",observer),("targets",targets),
          ("core",core),("archive",archive),("donor",donor))}
    guarded_support=extract(support,raw["support"],"support")
    axis=np.arange(-4,5)
    shifted=extract(archive,raw["archive"],"shifted_weights",np=np,axis=axis)
    measure=extract(observer,raw["observer"],"measure")
    plan=json.loads((root/"piano.json").read_bytes())
    for name,key in (("richiesta.txt","querySha256"),("metadati.csv","metadataSha256")):
        read(root/name,plan[key].lower())
    requests={(item["ref"],item["kind"]):item for item in plan["requests"]}
    items=json.loads((root/"acquisizione.json").read_bytes())
    index={(item["ref"],item["kind"]):item for item in items}
    refs_expected={ref for ref,_ in requests}
    assert index.keys()==requests.keys() and len(index)==len(items)==len(refs_expected)*3
    refs=sorted({ref for ref,_ in index})
    pairs=json.loads(raw["targets"])["candidates"]
    donors=[r for r in json.loads(raw["donor"])["broad"]["isolatedStars"]
            if r["dxArcsec"]**2+r["dyArcsec"]**2<=1260**2]
    assert len(pairs)==29 and len(donors)==31
    assert not {p[key] for p in pairs for key in ("faint","bright")}.intersection(r["id"] for r in donors)
    reports={}
    for ref in refs:
        products={}
        for kind in ("sciimg","mskimg","sciimgdaopsfcent"):
            item=index[ref,kind]
            request=requests[ref,kind]
            if item.get("unavailable"):
                products[kind]=dict(status="UNAVAILABLE")
                continue
            assert item["file"]==request["file"] and int(item["attempts"][-1]["http"])==200
            data,hdr=image(read(root/"fits"/item["file"],item["sha256"]))
            if kind=="sciimgdaopsfcent":
                assert data.shape==(23,23) and np.isfinite(data).all() and abs(data.sum()-1)<1e-5
                assert hdr["PIXELSUM"]==1 and np.unravel_index(data.argmax(),data.shape)==(11,11)
                assert -.00001<=-np.minimum(data,0).sum()<=.02
                data=np.maximum(data,0)
                data/=data.sum()
                products[kind]=dict(status="OK",array=data,fwhm=float(hdr["FWHM"]))
                continue
            assert (hdr["FIELDID"],hdr["FILTERID"],hdr["EXPTIME"])==(282,2,30)
            if kind=="sciimg":
                assert (hdr["CCDID"],hdr["QID"])==(8,1)
            else:
                assert hdr["CCD_ID"]==8 and hdr["AMP_ID"]==0
                assert hdr["ORIGNAME"]==f"ztf_{ref}_000282_zr_c08_o.fits"
            assert abs(hdr["OBSJD"]-request["obsjd"])<1e-6
            assert (hdr["INFOBITS"]==0 and hdr["SATURATE"]>0) if kind=="sciimg" else data.dtype.kind in "iu"
            products[kind]=dict(status="OK",image=(data,hdr,WCS(hdr).celestial))
        statuses={kind:row["status"] for kind,row in products.items()}
        record=dict(products=statuses)
        if statuses["sciimg"]=="OK":
            data,_,sky_wcs=products["sciimg"]["image"]
            def contains(position):
                projected=np.array(sky_wcs.world_to_pixel_values(*position))
                if not np.isfinite(projected).all():
                    return False
                x,y=np.rint(projected).astype(int)
                return bool(4<=x<data.shape[1]-4 and 4<=y<data.shape[0]-4)
            record["scienceGeometryPairs"]=[p["faint"] for p in pairs if all(map(contains,p["positions"]))]
            record["scienceGeometryDonors"]=[d["id"] for d in donors if contains((d["ra"],d["dec"]))]
            record["scienceShape"]=data.shape
        if all(statuses[kind]=="OK" for kind in ("sciimg","mskimg")):
            science,mask=(products[key]["image"] for key in ("sciimg","mskimg"))
            donor_states={row["id"]:guarded_support(np,[(row["ra"],row["dec"])],(science,mask),4,2050)
                          for row in donors}
            record["donors"]=donor_states
            record["geometry"]={p["faint"]:guarded_support(np,p["positions"],(science,mask),4,2050) for p in pairs}
            if statuses["sciimgdaopsfcent"]=="OK":
                empirical=products["sciimgdaopsfcent"]["array"]
                image_data,h,iw=science
                flags,_,mw=mask
                q=dict(np=np,extent=4,axis=axis,shifted_weights=shifted)
                assert all(h[key]==mask[1][key] for key in ("FIELDID","FILTERID","OBSJD","EXPTIME"))
                visit=dict(sigmaPixDn=1,zpMag=h["MAGZP"])
                results={}
                for pair in pairs:
                    result=measure(q,pair,image_data,flags,iw,mw,h,visit,empirical)
                    result.pop("formalSigmaDn",None)
                    results[pair["faint"]]=result
                record["nominal"]=results
        reports[ref]=record
    complete=sum(all(status=="OK" for status in v["products"].values()) for v in reports.values())
    result=dict(schema="BKL046_ZTF_WIDE_C08_REPLICA_SUPPORT_V1", visits=reports,
                completeVisits=complete, usableTargetStamps=sum(t["status"]=="OK" for v in reports.values()
                    for t in v.get("nominal",{}).values()),
                geometryStates=dict(Counter(state for v in reports.values() for state in v.get("geometry",{}).values())),
                planSha256=digest((root/"piano.json").read_bytes()),
                indexSha256=digest((root/"acquisizione.json").read_bytes()),
                scientificClosures=0,nativeExecutions=0)
    with output.open("x",encoding="utf-8",newline="\n") as file:
        json.dump(result,file,indent=2,sort_keys=True,allow_nan=False)
        file.write("\n")


if __name__=="__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))