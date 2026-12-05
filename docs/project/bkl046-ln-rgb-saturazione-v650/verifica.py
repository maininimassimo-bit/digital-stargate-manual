"""Read verified RGB and saturation follow-up XISFs and recompute diagnostics."""
import json
from hashlib import sha256
from math import fsum, isfinite
from pathlib import Path
import re
import struct
import sys
from types import ModuleType
from xml.etree import ElementTree as ET

PIN = "5de0846facc4ab313bec9bfe5dbbb3496bf23b4931e4ed8446869349d4f76d78"
RGB = struct.Struct("<196608d")
SIZE = 65536


def reuse(path):
    raw=Path(path).read_bytes()
    assert sha256(raw).hexdigest()==PIN
    module=ModuleType("ln_affine")
    exec(compile(raw,"ln_affine","exec"),module.__dict__)
    return module


def planar(raw):
    magic,length,reserved=struct.unpack_from("<8sII",raw)
    assert magic==b"XISF0100" and reserved==0 and 16+length<=len(raw)
    image,=ET.fromstring(raw[16:16+length]).findall("{*}Image")
    storage,offset,count=image.attrib["location"].split(":")
    offset,count=int(offset),int(count)
    assert (storage,image.attrib["geometry"],image.attrib["sampleFormat"],image.attrib["colorSpace"])==(
        "attachment","256:256:3","Float64","RGB")
    assert "compression" not in image.attrib
    assert image.get("pixelStorage","Planar")=="Planar" and image.get("byteOrder","little")=="little"
    assert count==RGB.size and 16+length<=offset<=len(raw)-count
    samples=RGB.unpack_from(raw,offset)
    assert all(map(isfinite,samples))
    return raw[offset:offset+count],[samples[i:i+SIZE] for i in range(0,len(samples),SIZE)]


def linear_fit(original,output,kernel):
    x,y=fsum(original)/SIZE,fsum(output)/SIZE
    slope=fsum((a-x)*(b-y) for a,b in zip(original,output,strict=True))/fsum((a-x)**2 for a in original)
    intercept=y-slope*x
    return {"gain":slope,"offset":intercept,"affineResidual":kernel.difference(output,(slope*a+intercept for a in original))}


def rgb(root,kernel):
    pin="61cb14bcdc3801c02cee5575587792d794a1c15dd91420a955e180a135594f43"
    data=kernel.read_archive(root,"local-normalization-rgb-analysis-v1","RGB",pin,29)
    report=json.loads(data["evidence/018-receipt.json"])
    assert report["status"]=="COMPLETED_NATIVE_LN_RGB_CHANNEL_CONTRACT" and report["build"]==1706
    assert report["newIndependentNoiseFields"]==0 and len(report["cases"])==4
    protocol=json.loads(kernel.leaf(data,"Protocollo-LocalNormalization-RGB-v1.json"))
    gains=protocol["targetChannelGains"]
    _,reference=planar(kernel.leaf(data,"reference.xisf"))
    verified={}
    rows=[]
    for case in report["cases"]:
        ident=case["caseID"]
        assert case["status"]=="OBSERVED" and case["executeReturned"] is True and case["saved"]
        assert case["geometry"]=={"width":256,"height":256,"channels":3,"bits":64}
        assert case["referenceDifference"]==case["reopenDifference"]==0
        packed,channel=planar(kernel.leaf(data,ident+".xisf"))
        native=case["outputPixels"]
        assert len(native)==3 and all(len(c)==SIZE for c in native)
        assert packed==RGB.pack(*(x for c in native for x in c))
        facts=[]
        for i,(before,after) in enumerate(zip(reference,channel,strict=True)):
            fit=linear_fit(before,after,kernel)
            expected=gains[i] if case["noScale"] else 1
            assert abs(fit["gain"]-expected)<3e-7
            assert fit["affineResidual"]["maxAbs"]<3e-8
            facts.append({"channel":"RGB"[i],**fit,"toReference":kernel.difference(after,before)})
        assert ident not in verified
        verified[ident]=packed
        rows.append({"case":ident,"noScale":case["noScale"],"channels":facts})
    assert verified["psf_location_only"]==verified["multiscale_location_only"]
    return {"archiveSha256":pin,"membersVerified":len(data),"build":1706,"xisfRead":5,
        "outputsBitExact":4,"locationOnlyOutputsBitExactAcrossMethods":True,"cases":rows}


def partition(reference,output,kernel):
    report={}
    for name,predicate in (("referenceBelow0_20",lambda x:x<0.20),("referenceFrom0_20",lambda x:x>=0.20)):
        pairs=[(a,b) for a,b in zip(reference,output,strict=True) if predicate(a)]
        before,after=zip(*pairs,strict=True)
        report[name]={"samples":len(pairs),**kernel.difference(after,before)}
    return report


def saturation(root,kernel):
    pin="2d1e986e0b19768a1a8d1dd1def604fb7c4e5d2dc9ce72dc9a5cb338c49b07a0"
    data=kernel.read_archive(root,"local-normalization-saturation-analysis-v1","saturazione",pin,32)
    report=json.loads(data["evidence/022-receipt.json"])
    assert report["status"]=="COMPLETED_NATIVE_LOCAL_NORMALIZATION_SATURATION_FOLLOWUP"
    assert report["build"]==1706 and report["newIndependentNoiseFields"]==0 and len(report["cases"])==4
    protocol=json.loads(kernel.leaf(data,"Protocollo-LocalNormalization-saturazione-v1.json"))
    threshold=protocol["saturationThreshold"]
    assert threshold==0.75
    ref_bits,reference=kernel.pixels(kernel.leaf(data,"reference.xisf"))
    assert ref_bits==kernel.PIXELS.pack(*report["referencePixels"])
    pairs={}
    facts=[]
    for case in report["cases"]:
        ident=case["caseID"]
        assert case["status"]=="OBSERVED" and case["geometry"]==kernel.GEOMETRY and case["saved"]
        assert case["referenceDifference"]==case["reopenDifference"]==0
        bits,after=kernel.pixels(kernel.leaf(data,ident+"-output.xisf"))
        assert bits==kernel.PIXELS.pack(*case["afterPixels"])
        before=case["beforePixels"]
        mode=ident.rsplit("_",1)[1]
        assert mode in ("relative","absolute") and case["executeReturned"] is (mode=="absolute")
        if mode=="relative":
            assert bits==kernel.PIXELS.pack(*before)
        scene=case["scene"]
        pairs.setdefault(scene,{})[mode]=kernel.PIXELS.pack(*before)
        log=kernel.leaf(data,ident+"-console.log").decode("utf-8-sig")
        split=log.rsplit("Estimating global scale factors",1)[1]
        fits,=re.findall(r"Fitting (\d+) stars: done",split)
        failed="Unable to compute a valid scale estimate (channel 0)" in split
        assert failed==(mode=="relative")
        assert sum(x>=threshold for x in before)==0
        facts.append({"case":ident,"scene":scene,"returned":case["executeReturned"],"globalScaleFittingStars":int(fits),
                      "scaleFailureInConsole":failed,"inputMaximum":max(before),"inputPixelsAtOrAboveAbsoluteThreshold":0,
                      "toReference":kernel.difference(after,reference),"referenceBrightnessPartitions":partition(reference,after,kernel)})
    assert len(pairs)==2 and all(options["relative"]==options["absolute"] for options in pairs.values())
    return {"archiveSha256":pin,"membersVerified":len(data),"build":1706,"absoluteThreshold":threshold,
        "xisfRead":5,"outputsBitExact":4,"referenceBitExact":True,"pairedInputBitExact":True,"cases":facts}


if __name__=="__main__":
    root,kernel_path,out=map(Path,sys.argv[1:])
    kernel=reuse(kernel_path)
    report={"schema":"BKL046-LN-RGB-saturation-v650","rgb":rgb(root,kernel),"saturation":saturation(root,kernel),
        "nativeTrialsStarted":0,"operationalValidation":False}
    with out.open("x",encoding="utf-8",newline="\n") as file:
        file.write(json.dumps(report,indent=2)+"\n")
