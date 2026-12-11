"""Stage a geometry-matched Float32/Float64 Drizzle reading discriminator."""
from copy import deepcopy
from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
from struct import Struct
import sys
from xml.etree import ElementTree as ET

NS="http://www.pixinsight.com/xdrz"
XISF="http://www.pixinsight.com/xisf"
HEAD=Struct("<8sII")
FORMATS={32:Struct("<f"),64:Struct("<d")}
PEDESTAL=F(1,2**16)


def require(ok,context):
    if not ok:
        raise ValueError(context)


def digest(data):
    return sha256(data).hexdigest()


def pin(path, expected):
    data=path.read_bytes()
    require(digest(data)==expected,"input bytes drift: "+path.name)
    return data


def put(path,data):
    with path.open("xb") as out:
        out.write(data)
    require(path.read_bytes()==data,"on-disk byte readback")
    return digest(data)


def put_json(path,value):
    return put(path,(json.dumps(value,sort_keys=True,indent=2)+"\n").encode())


def check_baseline_geometry(plan, sidecar):
    require(plan["scale"]==1 and plan["kernelFunctionSymbol"]=="Kernel_Square"
            and plan["originX"]==plan["originY"]==0.5 and plan["inputHints"]=="no-normalize",
            "frozen historical pixel geometry")
    for key in ("closePreviousImages","enableAdaptiveNormalization","enableCFA","enableLocalDistortion",
                "enableLocalNormalization","enableRejection","enableSurfaceSplines",
                "truncateOnOutOfRange","useLUT","useROI"):
        require(plan[key] is False,"unexpected historical option "+key)
    q=lambda name:f"{{{NS}}}{name}"
    require(sidecar.tag==q("xdrz") and sidecar.attrib=={"version":"1.0"},"XDRZ root")
    require([x.tag for x in sidecar]==list(map(q,("SourceImage","ReferenceGeometry","AlignmentOrigin",
            "AlignmentMatrix","LocationEstimates","ReferenceLocation","ScaleFactors","Weights"))),
            "mono source and transform only")
    require(sidecar[1].attrib=={"width":"64","height":"64","numberOfChannels":"1"}
            and sidecar[2].attrib=={"x":"0.5","y":"0.5"},"layout")
    require(tuple(map(F,sidecar[3].text.split(",")))==(1,0,0,0,1,0,0,0,1),"identity matrix")
    require(F(sidecar[4].text)==F(sidecar[5].text)==0 and F(sidecar[6].text)==1
            and F(sidecar[7].text)>0,"unit affine baseline")


def decode(data, bits):
    magic,size,reserved=HEAD.unpack_from(data)
    begin=HEAD.size+size
    require(magic==b"XISF0100" and reserved==0 and HEAD.size<begin<4096
            and not any(data[begin:4096]),"XISF framing")
    root=ET.fromstring(data[HEAD.size:begin])
    fmt=FORMATS[bits]
    require(root.tag==f"{{{XISF}}}xisf" and len(root)==1 and
            root[0].tag==f"{{{XISF}}}Image" and
            root[0].attrib==dict(geometry="64:64:1",sampleFormat=f"Float{bits}",colorSpace="Gray",
               byteOrder="little",bounds="0:1",location=f"attachment:4096:{4096*fmt.size}"),
            "input XISF geometry")
    samples=[F(v) for v, in fmt.iter_unpack(data[4096:])]
    require(len(samples)==4096,"input sample count")
    return samples


def transform(value, gain_mode, read_bits):
    read=F(FORMATS[read_bits].unpack(FORMATS[read_bits].pack(float(value)))[0])
    scaled=read if gain_mode=="identity" else read-F(1,2)+PEDESTAL
    require(0<scaled<1,"preserved interior output range")
    return F(FORMATS[32].unpack(FORMATS[32].pack(float(scaled)))[0])


def materialize(parent,output,config,plan,sidecar):
    report_path=parent/"riepilogo.json"
    report=json.loads(pin(report_path,config["fixtureReportPin"]))
    cases=report["controls"]
    require(len(cases)==6 and len(report["fixtureSha256"])==4,"control scope")
    frames={}
    for bits in (32,64):
        for label in ("a","b"):
            name=f"control-{label}-float{bits}.xisf"
            payload=pin(parent/name,report["fixtureSha256"][name])
            frames[bits,label]=decode(payload,bits)
            put(output/name,payload)
    ET.register_namespace("",NS)
    arms=[]
    for bits in (32,64):
        for mode in ("identity","centered"):
            for label in ("a","b"):
                image=f"control-{label}-float{bits}.xisf"
                desc=deepcopy(sidecar)
                desc[0].text=image
                if mode=="centered":
                    desc[4].text="0.5"
                    desc[5].text="0.0000152587890625"
                leaf=f"{mode}-{label}-float{bits}.xdrz"
                binary=ET.tostring(desc,encoding="utf-8",xml_declaration=True)
                sidecar_sha=put(output/leaf,binary)
                reread=ET.fromstring((output/leaf).read_bytes())
                require([ET.tostring(reread[j]) for j in (1,2,3,6,7)]==
                        [ET.tostring(sidecar[j]) for j in (1,2,3,6,7)],"geometry unchanged")
                require(reread[0].text==image and F(reread[4].text)==(F(1,2) if mode=="centered" else 0)
                        and F(reread[5].text)==(PEDESTAL if mode=="centered" else 0),
                        "rebased source and affine values")
                requested=deepcopy(plan)
                requested["dropShrink"]=1
                requested["inputData"]=[[True,leaf,""]]
                arms.append(dict(id=leaf.removesuffix(".xdrz"),fileBits=bits,mode=mode,label=label,
                    sourceFile=image,sourceSha256=report["fixtureSha256"][image],
                    sidecarTemplate=leaf,sidecarTemplateSha256=sidecar_sha,requestedParameters=requested))
    predictions=[]
    for row in cases:
        index=row["y"]*64+row["x"]
        q={}
        for bits in (32,64):
            for mode in ("identity","centered"):
                for read in (32,64):
                    a,b=(transform(frames[bits,tag][index],mode,read) for tag in ("a","b"))
                    q[f"file{bits}/{mode}/read{read}"]=dict(a=str(a),b=str(b),difference=str(a-b))
        expected32=F(row["decodedFloat32Difference"])
        expected64=F(row["decodedFloat64Difference"])
        require(all(F(q[k]["difference"])==expected32 for k in q if k!="file64/centered/read64"),
                "predicted saturated or Float32 input differential")
        require(F(q["file64/centered/read64"]["difference"])==expected64,
                "centered output distinguishes read precision")
        predictions.append(dict(case=row["case"],x=row["x"],y=row["y"],arms=q))
    return arms,predictions


def main():
    work,parent,output=map(Path,sys.argv[1:])
    raw=Path(__file__).with_name("protocollo.json").read_bytes()
    config=json.loads(raw)
    packets=config["historicalPins"]
    cache={k:pin(work/k,v) for k,v in packets.items()}
    plan=json.loads(cache[config["parameterPacket"]])
    sidecar=ET.fromstring(cache[config["sidecar"]])
    source=cache[config["historicalSource"]]
    require(b"return (z - Location( c ))*Scale( c ) + ReferenceLocation( c );" in source,
            "historical affine transform evidence")
    check_baseline_geometry(plan,sidecar)
    arms,predictions=materialize(parent,output,config,plan,sidecar)
    differing=sum(row["arms"]["file64/centered/read64"]["difference"] !=
                  row["arms"]["file64/centered/read32"]["difference"] for row in predictions)
    require(differing==4,"four discriminatory signatures")
    details=dict(schema="BKL046_DRIZZLE_CENTERED_READER_FIXTURE_V1", arms=arms,predictions=predictions,
                 pathsStillRelative=True,manifestCanLaunch=False, newNativeExecutions=0)
    evidence=put_json(output/"fixture.json",details)
    summary=dict(schema="BKL046_DRIZZLE_CENTERED_READER_OFFLINE_READBACK_V1",
                protocolSha256=digest(raw),fixtureManifestSha256=evidence,arms=len(arms),
                historicalPacketAndSidecarRehashed=True, centersVerified=len(predictions),
                distinguishingSignatures=differing, absoluteOutputPedestalExact=str(PEDESTAL),
                expectedOutputEncoding="Float32", affineBehaviorOnInstalledBuildVerified=False,
                actualReadPrecisionMeasured=False, nativeAdmissionRequested=False,
                nativeExecutions=0,scientificClosures=0)
    put_json(output/"riepilogo.json",summary)
    print(json.dumps(summary,sort_keys=True))


if __name__=="__main__":
    main()
