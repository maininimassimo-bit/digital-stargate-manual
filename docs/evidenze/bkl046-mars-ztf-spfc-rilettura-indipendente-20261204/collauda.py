from base64 import b64encode
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import struct
import sys
import xml.etree.ElementTree as ET

STORE, DEPS, HERE = map(Path,sys.argv[1:])
sys.path.insert(0,str(HERE))
import proprieta as probe
sys.path.insert(0,str(DEPS))
from astropy.io import fits
import numpy as np

def sha(raw):
    return sha256(raw).hexdigest()

def verified(path,pin):
    data=path.read_bytes()
    if sha(data)!=pin:
        raise ValueError(f"Pin differs for {path.name}")
    return data

def fixture(xisf, layout, values, mode=None):
    original=struct.unpack_from("<I",xisf,8)[0]+16
    root=ET.fromstring(xisf[16:original])
    image=root.find(probe.NS+"Image")
    data=xisf[original:]
    extras=[]
    for short,(type_name,code) in probe.TYPES.items():
        name=probe.PREFIX+short
        if mode=="missing" and short=="Version":
            continue
        target=root if mode=="root" and short=="Version" else image
        prop=ET.SubElement(target,probe.NS+"Property",id=name,type=type_name)
        value=values[name]
        if mode=="value" and short=="Counts":
            value+=1
        if not type_name.endswith("Vector"):
            prop.set("value",str(value))
            continue
        endian=">" if layout=="embedded" else "<"
        payload=struct.pack(endian+code,value)
        prop.set("length","1")
        if layout=="attach":
            prop.set("location",f"attachment:0000000000:{len(payload)}")
            extras.append((prop,payload))
        elif layout=="embedded":
            prop.set("location","embedded")
            inner=ET.SubElement(prop,probe.NS+"Data",encoding="base64",byteOrder="big")
            inner.text=b64encode(payload).decode("ascii")
        else:
            prop.set("location","inline:base64")
            prop.text=b64encode(payload).decode("ascii")
        if mode=="type" and short=="FWHMx":
            prop.set("type","F64Vector")
        prop.set("checksum","sha-256:"+("0"*64 if mode=="checksum" and short=="FWHMy" else sha(payload)))
    if mode=="duplicate":
        ET.SubElement(image,probe.NS+"Property",id="PCL:SPFC:Version",type="UInt32",value="1")
    if mode=="compressed":
        image.find(probe.NS+"Property").set("compression","zlib:8")
    image.set("location",f"attachment:0000000000:{len(data)}")
    length=len(ET.tostring(root,encoding="utf-8"))
    address=16+length
    image.set("location",f"attachment:{address:010d}:{len(data)}")
    tail=bytearray()
    for prop,payload in extras:
        ptr=address if mode=="overlap" else address+len(data)+len(tail)
        prop.set("location",f"attachment:{ptr:010d}:{len(payload)}")
        tail.extend(payload)
    xml=ET.tostring(root,encoding="utf-8")
    if len(xml)!=length:
        raise ValueError("Header substitution changed length")
    return b"XISF0100"+struct.pack("<II",length,0)+xml+data+tail

def refuse(call, code):
    try:
        call()
    except ValueError as error:
        if str(error)!=code:
            raise
    else:
        raise ValueError(f"Expected refusal missing for {code}")

def main():
    parser_path=STORE/"BKL046-MARS-ZTF-XISF-custodia-20261204/verifica.py"
    scope={"__name__":"archived_xisf_orion"}
    prior=sys.argv
    try:
        sys.argv=[prior[0],str(STORE),str(DEPS),str(HERE),str(HERE),str(HERE)]
        exec(compile(verified(parser_path,"4b947a5414c60eb3dd84121a82da392146531fd4162696f73b952a0ec9206cad"),
             str(parser_path),"exec"),scope)
    finally:
        sys.argv=prior
    parse, ns=scope["product_parser"]()
    ing=STORE/"BKL046-MARS-ZTF-ingressi-codificati-20261204"
    encoded=json.loads(verified(ing/"riscontro.json","41ec073f4050587a5e672f06771329ab8434ff9e9b368f9bbb6b0a00c0ebbe4e"))
    results={}
    for field in ("Orion","M20"):
        pin=encoded["fields"][field]["output"]
        source=verified(ing/pin["name"],pin["sha256"])
        with fits.open(BytesIO(source),checksum=True,memmap=False) as stack:
            header=stack[0].header.copy()
            original=stack[0].data.astype("<f4",copy=True)
        base=scope["fixture_data"](header,original.tobytes(),ns)
        parameters=dict(zip((probe.PREFIX+key for key in probe.TYPES),
                             (1.39,0.06,2.4,2.7,311,0.97,1),strict=True))
        slot=dict(operation=scope["OPERATION"],field=field,session=2,pid=741,creationFiletime="134400100100000000",
                  reservation="b5e3b2b1-35a2-4cfd-a5a2-f3d2c2e36372",request="offline-spfc-stage")
        expected_original=True
        def stage(raw,*,trial=slot,auth=expected_original,source_pin=pin["sha256"]):
            claim=dict(schema="BKL046_ZTF_SPFC_BASELINE_RECEIPT_V1",scope=trial,
                       fitsSha256=source_pin,xisfSha256=sha(raw),properties=parameters)
            return probe.verified_stage(raw,claim,slot,source_sha256=pin["sha256"],
                                         attest_original=lambda value:auth and value is claim)
        layouts={layout:stage(fixture(base,layout,parameters)) for layout in ("inline","embedded","attach")}
        refuse(lambda:stage(base),"SPFC_XISF_PROPERTY_SCOPE")
        for mode,code in (("missing","PROPERTY_SCOPE"),("root","PROPERTY_SCOPE"),("value","PROPERTY_VALUE"),
                          ("type","PROPERTY_TYPE"),("checksum","VECTOR_CHECKSUM"),("duplicate","PROPERTY_SCOPE"),
                          ("compressed","VECTOR_FORMAT"),("overlap","ATTACHMENT_OVERLAP")):
            refuse(lambda:stage(fixture(base,"attach" if mode=="overlap" else "inline",parameters,mode)),
                   "SPFC_XISF_"+code)
        baseline=fixture(base,"inline",parameters)
        refuse(lambda:stage(baseline,trial={**slot,"pid":742}),"SPFC_XISF_STAGE_SCOPE")
        refuse(lambda:stage(baseline,auth=False),"SPFC_XISF_STAGE_UNATTESTED")
        refuse(lambda:stage(baseline,source_pin="0"*64),"SPFC_XISF_STAGE_SCOPE")
        _,decoded=parse(baseline)
        if not np.array_equal(decoded.astype("<f4").view(np.uint32),original.view(np.uint32)):
            raise ValueError("SPFC metadata changed baseline pixels")
        report=dict(layouts=layouts,pinnedFitsSha256=pin["sha256"],samePixelBits=True,
                    pixels=int(original.size),rejectedCases=12)
        if field=="Orion":
            yy=np.arange(original.shape[0],dtype=np.float32)[:,None]
            model=np.broadcast_to((yy%113-56)/131072,original.shape)
            keep=original!=0
            values=model[keep]
            mid=values.size//2
            median=np.partition(values,mid)[mid]
            treated=np.zeros(original.shape,dtype="<f4")
            treated[keep]=(original[keep].astype(float)-values.astype(float)+float(median)).astype("<f4")
            proof=scope["verify_orion_product"](slot,parse=parse,source=source,baseline=baseline,
                model=scope["fixture_data"](header,model.astype("<f4",copy=False).tobytes(),ns),
                treatment=scope["fixture_data"](header,treated.tobytes(),ns),allowed_wcs_arcsec=1e-6)
            report["orionMgcControlPixels"]=proof["pixels"]
            report["orionWcsPositions"]=proof["gridSamples"]
        results[field]=report
    return dict(fields=results,realEncodedFits=True,syntheticSpfcProperties=True,syntheticMgcModel=True,
                productionSourceAttested=False,nativeExecutions=0,admissionRequested=False,scientificClosures=0)

if __name__=="__main__":
    print(json.dumps(main(),sort_keys=True,indent=2))
