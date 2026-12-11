"""Read the pinned XISF attachments and compute exact integer spatial moments."""
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
import xml.etree.ElementTree as ET

import numpy as np


def pinned(path, expected):
    before=path.stat()
    with path.open("rb") as stream:
        raw=stream.read()
    after=path.stat()
    assert (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns)==(
            after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns),path.name
    assert len(raw)==before.st_size and sha256(raw).hexdigest()==expected,path.name
    return raw


def decode(raw, envelope):
    signature,length,reserved=struct.unpack_from("<8sII",raw)
    assert signature==b"XISF0100" and reserved==0 and 16+length==envelope["headerByteLength"]
    header=raw[16:16+length]
    assert sha256(raw[:16+length]).hexdigest()==envelope["headerSha256"]
    document=ET.fromstring(header)
    image,=[node for node in document if node.tag.endswith("}Image")]
    width,height,channels=map(int,image.attrib["geometry"].split(":"))
    assert [width,height,channels]==envelope["geometry"] and channels==1
    assert image.attrib["sampleFormat"]==envelope["sampleFormat"]=="UInt16"
    assert image.attrib["colorSpace"]=="Gray" and image.attrib["imageType"]=="FLAT"
    assert "compression" not in image.attrib
    location,offset,size=image.attrib["location"].split(":")
    offset,size=int(offset),int(size)
    assert location=="attachment" and offset>=16+length
    assert offset==envelope["attachmentOffset"] and size==envelope["attachmentByteLength"]==width*height*2
    assert offset+size==len(raw) and envelope["byteOrder"]=="little"
    return np.frombuffer(raw,dtype="<u2",count=width*height,offset=offset).reshape(height,width)


def stats(values):
    count=values.size
    total=int(values.sum(dtype=np.int64))
    square_sum=int(np.square(values,dtype=np.int64).sum(dtype=np.int64))
    variance=Fraction(count*square_sum-total**2,count*(count-1))
    return dict(sumAdu=total,sumSquaresAdu2=square_sum,minAdu=int(values.min()),maxAdu=int(values.max()),
                meanAdu=round(total/count,9),sampleVarianceAdu2=round(float(variance),9),
                expectedNormalizedMean=total/(count*65535),
                expectedNormalizedVariance=float(variance/(65535**2)))


def measurement(left,right,region):
    x,y,width,height=(region[k] for k in ("x","y","width","height"))
    assert 0<=x<left.shape[1] and 0<=y<left.shape[0] and 1<width<=left.shape[1]-x and 1<height<=left.shape[0]-y
    area=np.s_[y:y+height,x:x+width]
    a,b=left[area],right[area]
    difference=np.subtract(a,b,dtype=np.int32)
    return dict(region=region,samples=a.size,left=stats(a),right=stats(b),difference=stats(difference),
                zeroSamples=[int(np.count_nonzero(a==0)),int(np.count_nonzero(b==0))],
                maxSamples=[int(np.count_nonzero(a==65535)),int(np.count_nonzero(b==65535))])


def main(root):
    data=root/"material"
    required={
        "calibration-pair-design.json":"98e850df01989fb0ba7d6b312574c23e61f154d456edd06e5377c694b774637d",
        "custody.json":"97c2a94b25003cf25295898d4feb06fb9f39719b94739afa6708d3d3b5c7b1f4",
        "calibration-envelope.json":"c9c8a8e81d6b49bbfe52392ecbf7d0717dcb566c58f7246e323ce4daa282e004",
    }
    design,custody,envelope=(json.loads(pinned(data/name,pin)) for name,pin in required.items())
    cohort,=[row for row in design["groups"] if row["groupRef"]=="CAL-SERIES-04"]
    assert cohort["frameKind"]=="FLAT" and len(cohort["pairs"])==5
    copies={row["inputRef"]:row for row in custody["copies"]}
    headers={row["inputRef"]:row["envelope"] for row in envelope["rows"]}
    assert len(copies)==10 and set(copies)==set(cohort["allInputRefs"])
    regions=[dict(regionRef="FULL_FRAME",x=0,y=0,width=2752,height=2160),*design["requiredPredeclaredRegions"]]
    result=[]
    for pair in cohort["pairs"]:
        frames=[]
        for ref,pin,date in zip(pair["inputRefs"],pair["sourceSha256"],pair["sourceDateObs"],strict=True):
            copy,header=copies[ref],headers[ref]
            entry=Path(copy["path"])
            assert entry.parent==root/"inputs" and pin==copy["sha256"]
            assert header["dateObs"]==date and header["exposureSeconds"]=="2.0" and header["filter"]=="L-Pro"
            raw=pinned(entry,pin)
            assert len(raw)==copy["byteLength"]
            frames.append(decode(raw,header))
        left,right=frames
        result.append(dict(pairRef=pair["pairRef"],inputRefs=pair["inputRefs"],
                           regions=[measurement(left,right,region) for region in regions]))
    print(json.dumps(dict(group=cohort["groupRef"],inputFiles=len(copies),pairs=result,sourcePins=required,
                           fullFrameAndPredeclaredRegions=True,independenceQualified=False,
                           detectorGainQualified=False,scientificAcceptance=False,nativeTrial=False,
                           admissionRequested=False,pixInsightStarted=False),sort_keys=True))


if __name__=="__main__":
    main(Path(sys.argv[1]))
