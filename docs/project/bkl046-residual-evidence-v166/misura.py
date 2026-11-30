"""Read-only installed-interface audit and reproducible synthetic XISF controls."""
from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import re
from struct import Struct
import sys
import xml.etree.ElementTree as ET

HEADER = Struct("<8sII")
NS = "http://www.pixinsight.com/xisf"
SIDE, OFFSET = 64, 4096
FORMATS = {32:Struct("<f"),64:Struct("<d")}
OBSERVATIONS = (
    ("same-word-positive",F(1,2)+F(1,2**28),F(1,2)+F(1,2**29)),
    ("same-word-negative",F(1,2)+F(1,2**29),F(1,2)+F(1,2**28)),
    ("same-word-both-below",F(1,2)-F(1,2**30),F(1,2)-F(1,2**29)),
    ("boundary-exact-tie",F(1,2)+F(1,2**25),F(1,2)),
    ("exact-zero",F(1,2)+F(1,2**30),F(1,2)+F(1,2**30)),
    ("retained-signal-direct",F(1,2)+F(1,2**23),F(1,2)),
)


def require(ok, why):
    if not ok:
        raise ValueError(why)


def sha(raw):
    return sha256(raw).hexdigest()


def scan_binary(raw, tokens):
    counts = {}
    for token in tokens:
        e = token.encode()
        wide = token.encode("utf-16le")
        # Identifier boundaries matter; the separately named process is a positive control.
        ascii_count = len(re.findall(rb"(?<![A-Za-z0-9_])"+re.escape(e)+rb"(?![A-Za-z0-9_])",raw))
        wide_count = raw.count(wide+b"\0\0")
        counts[token] = [ascii_count,wide_count]
    return counts


def once(path, data):
    with path.open("xb") as stream:
        stream.write(data)
    require(path.read_bytes() == data, "file readback")


def fixture(bits, samples):
    fmt = FORMATS[bits]
    values = [F(1,2)]*(SIDE*SIDE)
    for index,value in samples.items():
        values[index] = value
    raw = b"".join(fmt.pack(float(value)) for value in values)
    require(len(raw) == len(values)*fmt.size,"image extent")
    image = (f'<?xml version="1.0" encoding="UTF-8"?>'
             f'<xisf xmlns="{NS}" version="1.0">'
             f'<Image geometry="{SIDE}:{SIDE}:1" sampleFormat="Float{bits}" colorSpace="Gray"'
             f' byteOrder="little" bounds="0:1" location="attachment:{OFFSET}:{len(raw)}"/>'
             f'</xisf>').encode()
    framing = HEADER.pack(b"XISF0100",len(image),0)
    require(len(image)+len(framing)<OFFSET,"attachment start")
    return (framing+image).ljust(OFFSET,b"\0")+raw


def decode(path, bits):
    blob = path.read_bytes()
    magic,length,reserved = HEADER.unpack_from(blob)
    require(magic == b"XISF0100" and reserved == 0 and 0 < length < OFFSET-HEADER.size,"framing")
    xml_end = HEADER.size+length
    require(not any(blob[xml_end:OFFSET]),"padding")
    root = ET.fromstring(blob[HEADER.size:xml_end])
    require(root.tag == f"{{{NS}}}xisf" and root.attrib == {"version":"1.0"} and len(root)==1,
            "document structure")
    image = root[0]
    raw = blob[OFFSET:]
    fmt = FORMATS[bits]
    require(len(raw) == SIDE*SIDE*fmt.size, "attachment byte count")
    require(image.tag == f"{{{NS}}}Image" and not len(image) and
            image.attrib == dict(geometry=f"{SIDE}:{SIDE}:1",sampleFormat=f"Float{bits}",
                                 colorSpace="Gray",byteOrder="little",bounds="0:1",
                                 location=f"attachment:{OFFSET}:{len(raw)}"),"exact image descriptor")
    return raw,fmt


def controls(output):
    address = {name:(16+i)*SIDE+17 for i,(name,*_) in enumerate(OBSERVATIONS)}
    names = []
    traces = {}
    for bits in (64,32):
        for arm,column in (("a",1),("b",2)):
            path = output/f"control-{arm}-float{bits}.xisf"
            once(path,fixture(bits,{address[row[0]]:row[column] for row in OBSERVATIONS}))
            names.append(path)
            traces[bits,arm] = decode(path,bits)
    results = []
    for name,a,b in OBSERVATIONS:
        index = address[name]
        values = {}
        words = {}
        for bits in (64,32):
            actual = []
            for arm in ("a","b"):
                raw,fmt = traces[bits,arm]
                offset = index*fmt.size
                piece = raw[offset:offset+fmt.size]
                actual.append(F(fmt.unpack(piece)[0]))
                words[f"{arm}{bits}"] = piece.hex()
            values[bits] = actual[0]-actual[1]
            if bits==64:
                require(actual == [a,b], "Float64 attachment retains exact input")
        require((values[32]==0) == (name!="retained-signal-direct"),"Float32 collapse/control")
        require((values[64]==0) == (name=="exact-zero"),"Float64 zero control")
        if name=="retained-signal-direct":
            require(values[32]==values[64]==F(1,2**23),"representable positive control")
        results.append(dict(case=name,x=index%SIDE,y=index//SIDE,
                            decodedFloat64Difference=str(values[64]),decodedFloat32Difference=str(values[32]),
                            words=words))
    return {p.name:sha(p.read_bytes()) for p in names},results


def main():
    install,output=map(Path,sys.argv[1:])
    config_raw=Path(__file__).with_name("protocollo.json").read_bytes()
    config=json.loads(config_raw)
    layout={}
    for name in config["installedFiles"]:
        raw=(install/name).read_bytes()
        layout[name]=dict(sha256=sha(raw),bytes=len(raw))
        if name=="bin/PixInsight.exe":
            require(layout[name]["sha256"]==config["executablePin"],"installed executable drift")
        elif name=="bin/ImageIntegration-pxm.dll":
            binary=scan_binary(raw,config["moduleIdentifiers"])
        elif name.endswith("DrizzleIntegration.html"):
            text=raw.decode("utf-8-sig")
            plain=" ".join(re.sub(r"<[^>]+>"," ",text).split())
            help_hits={query:bool(re.search(query,plain,re.I)) for query in config["helpQueries"]}
        elif name.endswith("FileFormatInstance.h"):
            header=raw.decode("utf-8-sig")
            overloads={name:bool(re.search(r"bool\s+ReadImage\(\s*"+name+r"&\s+image\s*\)",header))
                       for name in ("FImage","DImage")}
        elif name.endswith("XISF-1.0-spec.html"):
            xml_documented=bool(re.search(rb'class="pidoc_code">Float64</span>',raw))
    require(all(overloads.values()) and xml_documented, "format API controls")
    require(all(sum(binary[name]) for name in ("DrizzleIntegration","ImageIntegration",
                "drizzle_integration","drizzle_weights")),"expected module controls")
    fixture_pins,traces=controls(output)
    result=dict(schema="BKL046_INSTALLED_PRECISION_INTERFACE_STATIC_AUDIT_V1",
                protocolSha256=sha(config_raw), observedInstallationFiles=layout,
                moduleIdentifierCountsAsciiAndUtf16=binary, installedGuideSearch=help_hits,
                sdkReadImageOverloads=overloads, Float64SampleFormatDocumented=xml_documented,
                fixtureSha256=fixture_pins, controls=traces,
                genericTypedInputDocumented=True, drizzleInputDecodePrecisionMeasured=False,
                drizzlePreStorageTapVerified=False,modulePrivateArithmeticInferred=False,
                nativeExecutions=0, scientificClosures=0, admissionRequested=False)
    data=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode()
    once(output/"riepilogo.json",data)
    print(data.decode(),end="")


if __name__=="__main__":
    main()
