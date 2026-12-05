"""Build the offline CFA fixture with no engine launch or absolute-path binding."""
from collections import Counter
import hashlib
import itertools
import json
from pathlib import Path
import struct
import sys
import xml.etree.ElementTree as ET
import zipfile

protocol_path, output=map(Path,sys.argv[1:])
raw=protocol_path.read_bytes()
p=json.loads(raw)
sha=lambda blob: hashlib.sha256(blob).hexdigest()
w,h,one=p["sourceGeometry"]
assert (w,h,one)==(32,32,1)

def xisf(samples,channels):
    assert len(samples)==w*h*channels and all(0<=value<=1 for value in samples)
    color="Gray" if channels==1 else "RGB"
    xml=(f'<?xml version="1.0" encoding="UTF-8"?><xisf version="1.0" '
         f'xmlns="http://www.pixinsight.com/xisf"><Image geometry="{w}:{h}:{channels}" '
         f'sampleFormat="Float32" colorSpace="{color}" bounds="0:1" '
         f'location="attachment:4096:{len(samples)*4}"/></xisf>').encode()
    return (b"XISF0100"+struct.pack("<II",len(xml),0)+xml).ljust(4096,b"\0")+struct.pack(f"<{len(samples)}f",*samples)

def sample_set(pattern,scene,frame):
    flat={"R":1/8,"G":1/4,"B":3/8}
    b_pos=next((x,y) for y in range(14,16) for x in range(14,16)
               if pattern[(y%2)*2+x%2]=="B")
    samples=[]
    for y,x in itertools.product(range(h),range(w)):
        channel=pattern[(y%2)*2+x%2]
        value=flat[channel]
        if scene=="blueImpulse" and frame==0 and (x,y)==b_pos:
            value+=1/8
        if scene=="spatialGradient":
            value+=(2*x-y+16)/512+frame*(x+y+1)/2048
        samples.append(value)
    return samples,b_pos

def sidecar(pattern,src,matrix):
    root=ET.Element("xdrz",{"version":"1.0","xmlns":"http://www.pixinsight.com/xdrz"})
    ET.SubElement(root,"SourceImage").text="inputs/rgb-sentinel.xisf"
    ET.SubElement(root,"CFASourceImage",{"pattern":pattern}).text=src
    ET.SubElement(root,"ReferenceGeometry",{"width":str(w),"height":str(h),"numberOfChannels":"3"})
    ET.SubElement(root,"AlignmentOrigin",{"x":"0.5","y":"0.5"})
    for key,text in (("AlignmentMatrix",",".join(matrix)),("LocationEstimates","0,0,0"),
                     ("ReferenceLocation","0,0,0"),("ScaleFactors","1,1,1"),("Weights","1,1,1")):
        ET.SubElement(root,key).text=text
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)

blobs={"protocollo.json":raw,"inputs/rgb-sentinel.xisf":xisf([0.125]*(w*h*3),3)}
cases=[]
for pattern,scene in itertools.product(p["patterns"],p["scenes"]):
    files=[]
    for frame in range(4):
        name=f"inputs/{pattern}-{scene}-{frame}.xisf"
        values,position=sample_set(pattern,scene,frame)
        baseline,_=sample_set(pattern,"flat",frame)
        if scene=="blueImpulse":
            changed=[i for i,(before,after) in enumerate(zip(baseline,values,strict=True)) if before!=after]
            assert changed==([position[1]*w+position[0]] if frame==0 else [])
        blobs[name]=xisf(values,1)
        files.append(name)
    for geometry in p["geometricConditions"]:
        sidecars=[]
        for frame,matrix in enumerate(p["transforms"][geometry]):
            name=f"sidecars/{pattern}-{scene}-{geometry}-{frame}.xdrz"
            raw_xml=sidecar(pattern,files[frame],matrix)
            parsed=ET.fromstring(raw_xml)
            d="{http://www.pixinsight.com/xdrz}"
            assert parsed.findtext(d+"CFASourceImage")==files[frame]
            assert parsed.findtext(d+"AlignmentMatrix").split(",")==matrix
            blobs[name]=raw_xml
            sidecars.append(name)
        for kernel,lut in p["kernels"]:
            cases.append(dict(pattern=pattern,scene=scene,geometry=geometry,kernel=kernel,useLUT=lut,
                              sidecars=sidecars,blueImpulseAt=list(position) if scene=="blueImpulse" else None))
assert len(cases)==72 and len({(c["pattern"],c["scene"],c["geometry"],c["kernel"],c["useLUT"]) for c in cases})==72
def js(value):
    return (json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
blobs["casi.json"]=js(cases)
blobs["manifest.json"]=js({key:dict(bytes=len(blob),sha256=sha(blob)) for key,blob in blobs.items()})
with zipfile.ZipFile(output,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for key,blob in sorted(blobs.items()):
        z.writestr(zipfile.ZipInfo(key,date_time=(2026,1,1,0,0,0)),blob,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
with zipfile.ZipFile(output) as z:
    assert z.testzip() is None and set(z.namelist())==set(blobs)
    assert all(sha(z.read(key))==sha(blob) for key,blob in blobs.items())
print(json.dumps(dict(cases=len(cases),files=len(blobs),sha256=sha(output.read_bytes()),
                      scenes=dict(Counter(case["scene"] for case in cases)),
                      requiresAbsolutePathBinding=True,nativeExecutions=0),sort_keys=True))
