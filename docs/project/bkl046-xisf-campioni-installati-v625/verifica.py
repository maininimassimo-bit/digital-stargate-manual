"""Compare two XISF container read paths on installed PixInsight samples."""
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
from xml.etree import ElementTree

PINS={
    "ar-src.xisf":"30006e9afb5708cbe8e8d7a9f74f86c78994a799602d6e675a4cbc6f4297f946",
    "ar-tgt.xisf":"3ff9f32a0ccf3aa7fb2f3714c48df9332e443b9e2930d9faba4b3fb23807d1ce",
    "psf-fit.xisf":"0ad555e34e7ffc5ed0e9305ca53382537de6c075e9fe42ad886d2e67de1dccdf",
}
def name(elem):
    return elem.tag.rsplit("}",1)[-1]

def unpack_pixels(raw,zstd):
    magic,size,reserved=struct.unpack_from("<8sII",raw)
    assert magic==b"XISF0100" and reserved==0 and 0<size<=65536
    root=ElementTree.fromstring(raw[16:16+size])
    image,=[node for node in root if name(node)=="Image"]
    width,height,channels=map(int,image.attrib["geometry"].split(":"))
    sample=image.attrib["sampleFormat"]
    width_of={"UInt8":1,"UInt16":2}[sample]
    expected=width*height*channels*width_of
    location=image.attrib["location"].split(":")
    if location==["embedded"]:
        data,=[node for node in image if name(node)=="Data"]
        assert data.attrib["encoding"]=="base64" and "subblocks" not in data.attrib
        encoded=b64decode("".join(data.text.split()),validate=True)
        descriptor=data.attrib
    else:
        device,offset,length=location
        start,count=int(offset),int(length)
        assert device=="attachment" and start>=16+size and start+count<=len(raw)
        encoded=raw[start:start+count]
        descriptor=image.attrib
    codec,declared,*shuffle=descriptor["compression"].split(":")
    assert codec in ("zstd","zstd+sh") and int(declared)==expected and "subblocks" not in descriptor
    result=zstd.ZstdDecompressor().decompress(encoded,max_output_size=expected)
    assert len(result)==expected
    if codec=="zstd+sh":
        size_of,=map(int,shuffle)
        assert size_of==width_of==2
        half=expected//2
        restored=bytearray(expected)
        restored[0::2]=result[:half]
        restored[1::2]=result[half:]
        result=restored
    else:
        assert not shuffle
    return (channels,height,width), sample, location[0], codec, result

def main(package):
    sys.path.insert(0,str(Path(package)))
    import numpy as np
    from xisf import XISF
    import zstandard as zstd

    root=Path(r"C:\Program Files\PixInsight\rsc\tpa")
    findings=[]
    for filename,pin in sorted(PINS.items()):
        source=root/filename
        raw=source.read_bytes()
        assert sha256(raw).hexdigest()==pin
        image=XISF(str(source),verify_checksums=True)
        meta=image.get_images_metadata()
        assert len(meta)==1
        array=image.read_image(0,data_format="channels_first")
        shape,sample,location,compression,pixels=unpack_pixels(raw,zstd)
        sample_sha=sha256(pixels).hexdigest()
        assert array.shape==shape and array.dtype.kind=="u"
        assert sha256(memoryview(np.ascontiguousarray(array)).cast("B")).hexdigest()==sample_sha
        assert sha256(source.read_bytes()).hexdigest()==pin
        creator=image.get_file_metadata().get("XISF:CreatorApplication",{}).get("value")
        assert creator=="PixInsight 1.9.3"
        findings.append({"file":filename,"fileSha256":pin,"pixelSha256":sample_sha,
                         "shapeCYX":shape,"sampleFormat":sample,"containerLocation":location,
                         "compression":compression,"creator":creator,"sampleBytes":len(pixels)})
    print(json.dumps({"schema":"BKL046-XISF-installed-native-samples-v625","findings":findings,
                      "decoderAgreement":True,"bothPathsUseZstandard":True,
                      "historicalSPCCExactPackageVerified":False,"pixInsightStarted":False,
                      "scientificClosures":0},indent=2))

if __name__=="__main__":
    main(sys.argv[1])
