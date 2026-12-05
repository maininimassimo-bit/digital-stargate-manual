"""Freeze the original NGC288 photometry cases for a PixInsight witness."""
import argparse
from hashlib import file_digest,sha256
from io import BytesIO
import json
from pathlib import Path
import runpy
import sys
from zipfile import ZIP_DEFLATED,ZipFile,ZipInfo

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("project","originals","drizzle","runtime","archive","receipt"):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    sys.path.insert(0,str(args.runtime))
    from astropy.io import fits
    import numpy as np
    parent=args.project/"BKL046-NGC288-rigioco-maschere-fotometria-20261204"
    lib=runpy.run_path(str(parent/"verifica.py"))
    checked=lib["checked"]
    source_hash="43bd1fc6fc8abc49d12163bb4d2525bdb6dda463058ec3d7ad00ad7c067b1d74"
    report=json.loads(checked(parent/"riscontro.json",source_hash))
    original=json.loads(checked(args.originals/"manifest.json",lib["BASE_PINS"]["manifest.json"]))
    protocol=json.loads(checked(args.originals/"protocollo.json",lib["BASE_PINS"]["protocollo.json"]))
    guest=json.loads(checked(args.drizzle/"esito-guest.json",lib["GUEST_SHA"]))
    records={(case["exposure"],case["source"]):case for case in report["records"]}
    if len(records)!=len(report["records"]) or len(records)!=64 or len(original)!=8:
        raise ValueError("Frozen experiment membership differs")
    pam={}
    for chip in (1,2):
        leaf=f"wfc{chip}_newpam.fits"
        pam[chip]=fits.getdata(BytesIO(checked(args.originals/leaf,protocol["pins"][leaf])))
    rows=[]
    members={}
    def write_member(archive,name,raw):
        leaf=ZipInfo(name)
        leaf.compress_type=ZIP_DEFLATED
        archive.writestr(leaf,raw)
        members[name]=sha256(raw).hexdigest()
    with ZipFile(args.archive,"x",compression=ZIP_DEFLATED,compresslevel=5) as archive:
        for item in original:
            exposure=item["root"]
            path=args.originals/item["name"]
            with path.open("rb") as stream:
                if file_digest(stream,"sha256").hexdigest()!=item["sha256"] or path.stat().st_size!=item["size"]:
                    raise ValueError(f"{exposure}: unverified original")
            with fits.open(path,memmap=True,do_not_scale_image_data=True) as hdus:
                if hdus[0].header["ROOTNAME"].lower()!=exposure or hdus[0].header["EXPTIME"]!=130:
                    raise ValueError(f"{exposure}: science metadata differs")
                for science in (h for h in hdus if h.name=="SCI"):
                    chip=science.header["CCDCHIP"]
                    version=science.ver
                    quality=hdus["DQ",version]
                    error=hdus["ERR",version]
                    visit=exposure[:6]+"010"
                    relative=f"result/{visit}/{exposure}_sci{version}_crmask.fits"
                    mask_pin=guest["files"][relative]
                    replay=lib["mask_data"](args.drizzle/"export"/relative,mask_pin,fits,np)
                    if (science.shape!=(2048,4096) or any(x.shape!=science.shape for x in (quality,error)) or
                        science.header["BUNIT"]!="ELECTRONS" or quality.header.get("BITPIX")!=16 or
                        quality.header.get("BZERO",0) not in (0,32768) or quality.header.get("BSCALE",1)!=1 or
                        any(h.header.get("BZERO",0) or h.header.get("BSCALE",1)!=1 for h in (science,error))):
                        raise ValueError(f"{exposure}: unsupported FITS representation")
                    for (exp,source),case in sorted(records.items()):
                        if exp!=exposure or case["chip"]!=chip:
                            continue
                        prior=case["original"]
                        projected=prior["projectedXY"]
                        cx,cy=(round(v) for v in projected)
                        cap=protocol["stampRadius"]
                        if not (cap<=cx<science.shape[1]-cap and cap<=cy<science.shape[0]-cap):
                            raise ValueError(f"{exp}/{source}: stamp not fully covered")
                        x0,y0=cx-cap,cy-cap
                        tile=np.s_[y0:cy+cap+1,x0:cx+cap+1]
                        dq=np.array(quality.data[tile],dtype=np.uint16)+np.uint16(quality.header.get("BZERO",0))
                        bare=dq&np.uint16(65535^4096)
                        replay_dq=bare|(replay[tile].astype(np.uint16)*4096)
                        planes={
                            "sci":(np.array(science.data[tile],dtype=np.float32),"ELECTRONS"),
                            "err":(np.array(error.data[tile],dtype=np.float32),error.header["BUNIT"]),
                            "pam":(np.array(pam[chip][tile],dtype=np.float64),"UNITLESS"),
                            "archived-dq":(dq.astype(np.int32),"BITMASK"),
                            "replay-dq":(replay_dq.astype(np.int32),"BITMASK"),
                            "clear4096-dq":(bare.astype(np.int32),"BITMASK"),
                        }
                        folder=f"{exposure}/{source}"
                        paths={}
                        for label,(array,unit) in planes.items():
                            image=fits.PrimaryHDU(array)
                            image.header["BUNIT"]=unit
                            image.header["ROOTNAME"]=exposure
                            image.header["CCDCHIP"]=chip
                            image.header["EXPTIME"]=130.0
                            image.header["DET_X0"]=x0
                            image.header["DET_Y0"]=y0
                            data=BytesIO()
                            image.writeto(data)
                            raw=data.getvalue()
                            with fits.open(BytesIO(raw)) as restored:
                                if not np.array_equal(array,restored[0].data,equal_nan=True):
                                    raise ValueError(f"{folder}/{label}: serialization differs")
                            name=f"{folder}/{label}.fits"
                            write_member(archive,name,raw)
                            paths[label]=name
                        rows.append({"exposure":exposure,"sourceId":source,"chip":chip,"detectorX0Y0":[x0,y0],
                                     "detectorProjectedXY":projected,"stampProjectedXY":[projected[0]-x0,projected[1]-y0],
                                     "originalFitsSha256":item["sha256"],"replayMaskSha256":mask_pin["sha256"],
                                     "previousOfflineOutcomes":{key:case[key] for key in ("original","replay","without4096")},
                                     "planes":paths})
        if len(rows)!=64 or len(members)!=384:
            raise ValueError("Serialization did not preserve all original cases")
        manifest={"schema":"BKL046_NGC288_NATIVE_WITNESS_CANDIDATE_INPUT_V1","offlineSourceSha256":source_hash,
                  "originPx":0,"coordinateOrder":"x,y","scope":"Separate SCI, ERR, PAM and integer DQ panes",
                  "apertureProtocol":protocol,"expectedR4AdmissionRequired":True,
                  "pixInsightExecuted":False,"cases":rows,"sha256":members.copy()}
        write_member(archive,"manifest.json",(json.dumps(manifest,sort_keys=True,allow_nan=False)+"\n").encode())
    with ZipFile(args.archive) as reread:
        if set(reread.namelist())!=set(members) or any(sha256(reread.read(name)).hexdigest()!=pin for name,pin in members.items()):
            raise ValueError("Native witness package verification failed")
    with args.archive.open("rb") as source:
        digest=file_digest(source,"sha256").hexdigest()
    summary={"schema":"BKL046_NGC288_NATIVE_WITNESS_CANDIDATE_RECEIPT_V1","cases":len(rows),
             "members":len(members),"archiveSha256":digest,"pixInsightExecuted":False,
             "scientificClosure":False}
    with args.receipt.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(summary,out,sort_keys=True,indent=2)
        out.write("\n")

if __name__=="__main__":
    main()
