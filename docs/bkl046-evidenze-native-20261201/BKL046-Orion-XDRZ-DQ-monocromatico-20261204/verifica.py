from base64 import b64decode,b64encode
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import ast
import json
import struct
import sys
import textwrap
import xml.etree.ElementTree as ET
import zipfile

PCL_CPP="f7a2262176df79db36d775153c3e94f75be8126a71f5076ea951ef409d731208"
PCL_HEADER="9355530cf234413eda4c6cfa0484b59cd71bb4a211f7e8c2b0d42056563bd314"
ARCHIVE="1b1905e51734c13c4c9faf980ffd1f5e54743b3d79265f8807f8eed0f2eb7e9a"
PLAN="ecdea506926ed92ad2a55a8b92fba15c585ff426a1b2d055ecbe2178457de368"
ENGINE={"resample.py":"00b8d27ed5200ded69d5175b92daa3b2c7f13d5a3ec3442131c1ac62b1d1b49b",
        "cdrizzle.cp312-win_amd64.pyd":"a6a7029c1c3c593784cf437d791bc9a536d6ff5f3ad50c7a8404e3b038845e73"}
BASE="e9f2a4b06da78db8f15bd2b676c86d439b4b895fb060353d9f2f52044b72ec9b"
XML="http://www.pixinsight.com/xdrz"
XISF="http://www.pixinsight.com/xisf"
XSI="http://www.w3.org/2001/XMLSchema-instance"
SIZE=33
NORMAL=.05**2
REJECT=4
RESERVED=64
ET.register_namespace("",XML)
ET.register_namespace("xsi",XSI)


def tag(name):
    return "{"+XML+"}"+name


def digest(raw):
    return sha256(raw).hexdigest()


def read(path,pin):
    raw=path.read_bytes()
    if digest(raw)!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def decode_xisf(raw,np):
    if raw[:8]!=b"XISF0100":
        raise ValueError("Invalid XISF prefix")
    length,reserved=struct.unpack_from("<II",raw,8)
    root=ET.fromstring(raw[16:16+length])
    image=root.find(f"{{{XISF}}}Image")
    if reserved or image is None or image.attrib!={
        "geometry":"33:33:1","sampleFormat":"Float32","colorSpace":"Gray","bounds":"0:1",
        "location":"attachment:4096:4356"} or len(raw)!=4096+4356:
        raise ValueError("Unexpected XISF structure")
    return np.frombuffer(raw,offset=4096,dtype="<f4").reshape(SIZE,SIZE)


def pack_xisf(data,header,np):
    if not(np.isfinite(data).all() and (data>=0).all() and (data<=1).all()):
        raise ValueError("Invalid witness intensity")
    return header[:4096]+np.asarray(data,dtype="<f4").tobytes()


def xml(source,matrix,mask):
    root=ET.Element(tag("xdrz"),{"version":"1.1","{"+XSI+"}schemaLocation":XML+" http://pixinsight.com/xdrz/xdrz-1.1.xsd"})
    ET.SubElement(root,tag("CreationTime")).text="2026-01-01T00:00:00Z"
    ET.SubElement(root,tag("SourceImage")).text=source
    ET.SubElement(root,tag("ReferenceGeometry"),width=str(SIZE),height=str(SIZE),numberOfChannels="1")
    ET.SubElement(root,tag("AlignmentOrigin"),x="0",y="0")
    ET.SubElement(root,tag("AlignmentMatrix")).text=",".join(format(float(v),".17g") for v in matrix.ravel())
    for name,value in (("LocationEstimates","0"),("ReferenceLocation","0"),("ScaleFactors","1"),("Weights","1")):
        ET.SubElement(root,tag(name)).text=value
    if mask is not None:
        m=ET.SubElement(root,tag("RejectionMap"),width=str(SIZE),height=str(SIZE),numberOfChannels="1")
        ET.SubElement(m,tag("ChannelData")).text=b64encode(mask.tobytes()).decode("ascii")
    return ET.tostring(root,encoding="utf-8",xml_declaration=True)+b"\n"


def decode_mask(raw,np):
    root=ET.fromstring(raw)
    if root.tag!=tag("xdrz") or root.get("version")!="1.1":
        raise ValueError("Unexpected XDRZ version")
    m=root.find(tag("RejectionMap"))
    if m is None:
        return np.zeros((SIZE,SIZE),dtype="uint8")
    if m.attrib!={"width":str(SIZE),"height":str(SIZE),"numberOfChannels":"1"}:
        raise ValueError("Wrong mask dimensions")
    children=list(m)
    if len(children)!=1 or children[0].tag!=tag("ChannelData") or children[0].attrib:
        raise ValueError("Unexpected ChannelData")
    data=b64decode(children[0].text,validate=True)
    if len(data)!=SIZE*SIZE:
        raise ValueError("Wrong mask length")
    return np.frombuffer(data,dtype="uint8").reshape(SIZE,SIZE)


def rejected_mask(raw,np):
    return (decode_mask(raw,np)&0x3f)!=0


def witness(base,blobs,np):
    reference=np.full((SIZE,SIZE),.25,dtype="float32")
    shifted=np.full((SIZE,SIZE),.5,dtype="float32")
    assert reference.shape==shifted.shape
    shift=np.array([2.,-1.])
    marked=(15,12)
    shifted[marked[1],marked[0]]=.875
    shifted[16,18]=.625
    blobs["witness/reference.xisf"]=pack_xisf(reference,base,np)
    blobs["witness/shifted.xisf"]=pack_xisf(shifted,base,np)
    to_source=np.eye(3)
    to_source[:2,2]=shift
    raw_mask=np.zeros(shifted.shape,dtype="uint8")
    raw_mask[marked[1],marked[0]]=REJECT
    blobs["witness/reference.xdrz"]=xml("reference.xisf",np.eye(3),None)
    variants={"unmasked":None,"activeBit":raw_mask,"reservedBit":raw_mask//REJECT*RESERVED}
    for mode,mask in variants.items():
        name=f"witness/shifted-{mode}.xdrz"
        blobs[name]=xml("shifted.xisf",to_source,mask)
        if mask is not None:
            np.testing.assert_array_equal(decode_mask(blobs[name],np),mask)
    # Independent rectangular overlap, using a fixed zero-centered reference convention.
    predictions=[]
    for scale in (1,2):
        half=.35
        output=(np.arange(SIZE*scale)+.5)/scale-.5
        yy,xx=np.mgrid[:SIZE,:SIZE]
        arms={}
        for mode in ("detector","reference","ignored"):
            sum_value=np.zeros((len(output),len(output)))
            sum_weight=np.zeros_like(sum_value)
            for name,image,delta in (("first",reference,(0,0)),("second",shifted,shift)):
                for sy,sx in zip(yy.flat,xx.flat,strict=True):
                    x,y=sx-delta[0],sy-delta[1]
                    address=(sx,sy) if mode=="detector" else (x,y)
                    if name=="second" and mode!="ignored" and address==marked:
                        continue
                    size=.5/scale
                    wx=np.maximum(0,np.minimum(output+size,x+half)-np.maximum(output-size,x-half))
                    wy=np.maximum(0,np.minimum(output+size,y+half)-np.maximum(output-size,y-half))
                    overlap=np.outer(wy,wx)/(.7*.7)
                    sum_weight+=overlap
                    sum_value+=overlap*float(image[sy,sx])
            value=np.divide(sum_value,sum_weight,out=np.zeros_like(sum_value),where=sum_weight>0)
            arms[mode]=(sum_weight,value)
        probes=[]
        for x,y in ((13,13),(15,12),(16,17)):
            ox=x*scale
            oy=y*scale
            probes.append(dict(outputPixel=[ox,oy],referenceCenter=[float(output[ox]),float(output[oy])],
                               models={m:dict(weight=float(w[oy,ox]),value=float(v[oy,ox])) for m,(w,v) in arms.items()}))
        fingerprints={tuple((p["models"][k]["weight"],p["models"][k]["value"]) for p in probes)
                      for k in arms}
        if len(fingerprints)!=3:
            raise ValueError("Synthetic witness does not distinguish addressing")
        predictions.append(dict(scale=scale,pixfrac=.7,probes=probes))
    return predictions


def main():
    archive,out,runtime,engine,pix=map(Path,sys.argv[1:])
    sys.path[:0]=[str(runtime),str(engine)]
    import numpy as np
    for name,pin in ENGINE.items():
        read(engine/"drizzle"/name,pin)
    from drizzle.resample import Drizzle
    cpp=read(pix/"src/pcl/DrizzleData.cpp",PCL_CPP)
    header=read(pix/"include/pcl/DrizzleData.h",PCL_HEADER)
    if b"ParseRejectionMap(" not in cpp or b").FromBase64()" not in cpp or b"& 0x3F" not in header:
        raise ValueError("Expected installed serialization contract absent")
    oy,ox=np.mgrid[-27:28,-27:28]
    scope=dict(np=np,Drizzle=Drizzle,output_x=ox,output_y=oy,radii=(.25,),subdivisions=(48,),nominal_area=NORMAL)
    raw=read(archive/"BKL046-N11B-ACS-drizzle-flusso-apertura-fissa-20261204"/"verifica.py",BASE).decode()
    main_f=next(n for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef) and n.name=="main")
    for n in main_f.body:
        if isinstance(n,ast.FunctionDef) and n.name in ("coadd","geometry","integrate"):
            code=textwrap.dedent("".join(raw.splitlines(keepends=True)[n.lineno-1:n.end_lineno]))
            exec(compile(code,"<pinned drizzling routines>","exec"),scope)
    coadd,geometry,integrate=(scope[k] for k in ("coadd","geometry","integrate"))
    checkpoint=archive/"BKL046-Orion-Drizzle-riferimento-nativo-20261204"/"riferimento.zip"
    pin=read(checkpoint,ARCHIVE)
    records=[]
    blobs={}
    with zipfile.ZipFile(BytesIO(pin)) as z:
        plan=z.read("piano-riferimento.json")
        if digest(plan)!=PLAN:
            raise ValueError("Frozen experiment plan changed")
        source=json.loads(plan)
        inverse_maps={}
        for row in source["rows"]:
            cases=[case for case in row["rows"] if not case["noMaskBridgeEligible"]]
            if not cases:
                continue
            key=f'ext{row["anchorExtension"]}-{row["anchorX"]}-{row["anchorY"]}-{row["root"]}'
            base=z.read(f"images/{key}.xisf")
            control=z.read(f"controls/{key}-dq-probe.xisf")
            quiet=decode_xisf(base,np)
            sentinel=decode_xisf(control,np)
            excluded=quiet!=sentinel
            if int(excluded.sum())!=row["blockedDqSamples"] or not np.all((quiet[excluded]==.5)&(sentinel[excluded]==.875)):
                raise ValueError("Cannot derive exact mask from prior two images")
            detector_to_ref=np.asarray(row["inputToReference"])
            ref_to_detector=np.asarray(row["referenceToInput"])
            np.testing.assert_allclose(detector_to_ref@ref_to_detector,np.eye(3),rtol=0,atol=2e-14)
            if not inverse_maps:
                inverse_maps=witness(base,blobs,np)
            for label,data in (("quiet",base),("probe",control)):
                blobs[f"science/{key}-{label}.xisf"]=data
                for role,bits in (("active",excluded.astype("uint8")*REJECT),("reserved",excluded.astype("uint8")*RESERVED)):
                    path=f"science/{key}-{label}-{role}.xdrz"
                    blobs[path]=xml(f"{key}-{label}.xisf",ref_to_detector,bits)
                    np.testing.assert_array_equal(decode_mask(blobs[path],np),bits)
            active=rejected_mask(blobs[f"science/{key}-quiet-active.xdrz"],np)
            reserved=rejected_mask(blobs[f"science/{key}-quiet-reserved.xdrz"],np)
            np.testing.assert_array_equal(active,excluded)
            if np.any(reserved):
                raise ValueError("Reserved bit unexpectedly rejected")
            yy,xx=np.mgrid[:SIZE,:SIZE]
            detector=np.stack([xx,yy,np.ones_like(xx)],axis=-1)
            ref=(detector@detector_to_ref.T)[...,:2]
            sky=(ref-np.asarray(row["referenceApertureCenter"]))*.05
            ref_x,ref_y=np.moveaxis(np.floor(ref+.5).astype("int64"),-1,0)
            inside=(ref_x>=0)&(ref_x<SIZE)&(ref_y>=0)&(ref_y<SIZE)
            reference_reject=np.zeros_like(excluded)
            reference_reject[inside]=excluded[ref_y[inside],ref_x[inside]]
            for case in cases:
                r,p,s,f=(case[k] for k in ("radius","pixfrac","scale","phase"))
                pos=np.stack([(ox-f)*s,(oy-f)*s],axis=-1)
                geom=geometry(pos,np.broadcast_to([s,0],pos.shape),np.broadcast_to([0,s],pos.shape))[r,48]
                area=np.full(ox.shape,s*s)
                use,fraction=geom
                evaluated={}
                for role,mask in (("active_detector",active),("active_reference_hypothesis",reference_reject),
                                  ("unmasked",reserved)):
                    totals=[]
                    weights=[]
                    pixels=[]
                    for im in (quiet,sentinel):
                        plane,w=coadd([dict(science=im,weights=(~mask).astype("float32"),
                                            sky=sky,exposure=1.)],s,p,"gaia",f)
                        good=(w>0)&np.isfinite(plane)
                        decoded=(plane.astype(np.float64)-.5)*row["encodingRatePerUnit"]
                        rate=integrate(decoded,good,area,geom)
                        totals.append(rate)
                        weights.append(w[use][fraction>0])
                        pixels.append(decoded[use][fraction>0])
                    np.testing.assert_array_equal(weights[0],weights[1])
                    evaluated[role]=dict(totals=totals,weights=weights[0],samples=pixels)
                a=evaluated["active_detector"]
                b=evaluated["unmasked"]
                c=evaluated["active_reference_hypothesis"]
                np.testing.assert_array_equal(a["samples"][0],a["samples"][1])
                if min(a["totals"])<=0 or b["totals"][0] is None or b["totals"][1] is None:
                    raise ValueError("Reference aperture missing")
                active_vs_unmasked=float(np.max(np.abs(a["weights"]-b["weights"])))
                np.testing.assert_allclose(active_vs_unmasked,case["maximumWeightMismatch"],rtol=0,atol=1e-6)
                change=100*(b["totals"][1]-b["totals"][0])/a["totals"][0]
                if abs(change)<.005 or active_vs_unmasked<=0:
                    raise ValueError("Affected aperture failed to expose mask difference")
                records.append(dict(image=key,scale=s,pixfrac=p,phase=f,radius=r,maskedPixels=int(active.sum()),
                                    detectorProbeEffectPp=0.,unmaskedProbeEffectPp=change,
                                    maximumWeightDifference=active_vs_unmasked,
                                    referenceAddressingHasSameWeights=bool(np.array_equal(a["weights"],c["weights"])),
                                    referenceAddressingHasSameSamples=bool(np.array_equal(a["samples"][1],c["samples"][1])),
                                    decoderConventionPending=True))
    if len(records)!=8 or len({r["image"] for r in records})!=6:
        raise ValueError("Prior DQ effect set changed")
    result=dict(schema="BKL046_ACS_XDRZ_MONOCHROME_DQ_WITNESS_V1",affected=records,syntheticWitness=inverse_maps,
                sdkPins=dict(cpp=PCL_CPP,header=PCL_HEADER),referenceArchiveSha256=ARCHIVE,
                bitRepresentation=dict(rejection=REJECT,reserved=RESERVED),
                actualNativeAddressingVerified=False,standaloneNodeOrPythonNoPixInsight=True,admissionRequested=False)
    report=(json.dumps(result,indent=2,allow_nan=False)+"\n").encode()
    blobs["riscontro.json"]=report
    blobs["manifest.json"]=(json.dumps({k:dict(bytes=len(v),sha256=digest(v)) for k,v in sorted(blobs.items())},
                                       indent=2)+"\n").encode()
    with zipfile.ZipFile(out/"xdrz-maschera.zip","x",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for name,raw in sorted(blobs.items()):
            z.writestr(zipfile.ZipInfo(name,date_time=(2026,1,1,0,0,0)),raw,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    with zipfile.ZipFile(out/"xdrz-maschera.zip") as z:
        if z.testzip() is not None or any(z.read(name)!=raw for name,raw in blobs.items()):
            raise ValueError("Fixture custody failure")
    with (out/"riscontro.json").open("xb") as f:
        f.write(report)


if __name__=="__main__":
    main()

