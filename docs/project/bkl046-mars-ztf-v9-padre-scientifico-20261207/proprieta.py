"""Independent, bounded readback of the mono SPFC stage in an admitted XISF."""
from base64 import b64decode
from hashlib import sha256
import math
import re
import struct
import xml.etree.ElementTree as ET

NS="{http://www.pixinsight.com/xisf}"
PREFIX="PCL:SPFC:"
TYPES={
    "ScaleFactors":("F64Vector","d"),"Sigmas":("F64Vector","d"),
    "FWHMx":("F32Vector","f"),"FWHMy":("F32Vector","f"),"Counts":("I32Vector","i"),
    "NormalizationFactor":("Float64","d"),"Version":("UInt32","I"),
}
HEX=re.compile(r"[a-f0-9]{64}")


def need(ok,error):
    if not ok:
        raise ValueError(error)


def digest(raw):
    return sha256(raw).hexdigest()


def read_header(raw):
    need(type(raw) is bytes and 16<len(raw)<=160*1024**2 and raw[:8]==b"XISF0100","SPFC_XISF_HEADER")
    count,reserved=struct.unpack_from("<II",raw,8)
    end=16+count
    need(reserved==0 and 1<=count<=2*1024**2 and end<len(raw),"SPFC_XISF_HEADER_BOUNDS")
    text=raw[16:end].decode("utf-8")
    need("<!" not in text,"SPFC_XISF_MARKUP_DECLARATION")
    try:
        root=ET.fromstring(text)
    except ET.ParseError as error:
        raise ValueError("SPFC_XISF_XML") from error
    images=root.findall(NS+"Image")
    need(root.tag==NS+"xisf" and root.get("version")=="1.0" and len(images)==1,"SPFC_XISF_IMAGE_COUNT")
    return root,images[0],end


def attachment(loc, end, size):
    match=re.fullmatch(r"attachment:([0-9]{1,14}):([0-9]{1,14})",loc)
    need(match is not None,"SPFC_XISF_LOCATION")
    offset,count=map(int,match.groups())
    need(end<=offset and 1<=count and offset+count<=size,"SPFC_XISF_ATTACHMENT_RANGE")
    return offset,offset+count


def parse_vector(node,raw,end,occupied,code):
    need(node.get("length")=="1" and "value" not in node.attrib and "compression" not in node.attrib,
         "SPFC_XISF_VECTOR_FORMAT")
    allowed={"id","type","length","location","byteOrder","checksum"}
    need(set(node.attrib)<=allowed,"SPFC_XISF_VECTOR_FIELDS")
    location=node.get("location","")
    encoding=None
    order=node.get("byteOrder","little")
    checksum=node.get("checksum")
    if location=="embedded":
        child=list(node)
        need(len(child)==1 and child[0].tag==NS+"Data" and not list(child[0])
             and not (node.text or "").strip() and not (child[0].tail or "").strip(),
             "SPFC_XISF_EMBEDDED_DATA")
        payload=child[0]
        need(set(payload.attrib)<={"encoding","byteOrder","checksum"} and
             not ("byteOrder" in node.attrib and "byteOrder" in payload.attrib) and
             not (checksum is not None and "checksum" in payload.attrib),"SPFC_XISF_VECTOR_FIELDS")
        encoding=payload.get("encoding")
        need(encoding in ("base64","hex"),"SPFC_XISF_VECTOR_ENCODING")
        order=payload.get("byteOrder",order)
        checksum=payload.get("checksum",checksum)
        text=payload.text or ""
    elif location.startswith("inline:"):
        need(not list(node),"SPFC_XISF_EMBEDDED_DATA")
        encoding=location.removeprefix("inline:")
        need(encoding in ("base64","hex"),"SPFC_XISF_VECTOR_ENCODING")
        text=node.text or ""
    else:
        need(not list(node) and not (node.text or "").strip(),"SPFC_XISF_VECTOR_FORMAT")
        low,high=attachment(location,end,len(raw))
        need(high-low==struct.calcsize(code) and not any(low<b and a<high for a,b in occupied),
             "SPFC_XISF_ATTACHMENT_OVERLAP")
        occupied.append((low,high))
        data=raw[low:high]
    if encoding is not None:
        text="".join(text.split())
        need(1<=len(text)<=32,"SPFC_XISF_VECTOR_LENGTH")
        try:
            data=b64decode(text,validate=True) if encoding=="base64" else bytes.fromhex(text)
        except ValueError as error:
            raise ValueError("SPFC_XISF_VECTOR_ENCODING") from error
    need(order in ("little","big") and len(data)==struct.calcsize(code),"SPFC_XISF_VECTOR_LENGTH")
    if checksum is not None:
        need(checksum=="sha-256:"+digest(data),"SPFC_XISF_VECTOR_CHECKSUM")
    value,=struct.unpack(("<" if order=="little" else ">")+code,data)
    return value


def scalar(node,code):
    need(set(node.attrib)=={"id","type","value"} and not list(node) and not (node.text or "").strip(),
         "SPFC_XISF_SCALAR_FORMAT")
    text=node.attrib["value"]
    need(len(text)<=45,"SPFC_XISF_SCALAR_LENGTH")
    pattern=r"(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?" if code=="d" else r"[0-9]{1,10}"
    need(re.fullmatch(pattern,text),"SPFC_XISF_SCALAR_ENCODING")
    return float(text) if code=="d" else int(text)


def compare_properties(raw,expected):
    root, image, end=read_header(raw)
    need(image.get("geometry")=="3072:3080:1" and image.get("sampleFormat")=="Float32",
         "SPFC_XISF_IMAGE_PROFILE")
    occupied=[attachment(image.get("location",""),end,len(raw))]
    named=[node for node in root.iter(NS+"Property") if node.get("id","").startswith(PREFIX)]
    own=[node for node in image.findall(NS+"Property") if node.get("id","").startswith(PREFIX)]
    wanted=[PREFIX+key for key in TYPES]
    need(len(own)==len(wanted)==len(named) and sorted(node.get("id") for node in own)==sorted(wanted),
         "SPFC_XISF_PROPERTY_SCOPE")
    need(type(expected) is dict and set(expected)==set(wanted),"SPFC_XISF_ATTESTED_SCHEMA")
    for node in own:
        ident=node.attrib["id"]
        short=ident.removeprefix(PREFIX)
        type_name,code=TYPES[short]
        need(node.get("type")==type_name,"SPFC_XISF_PROPERTY_TYPE")
        planned=expected[ident]
        need(type(planned) is int if code in "iI" else type(planned) in (float,int),
             "SPFC_XISF_ATTESTED_VALUE")
        lower=0 if short=="Sigmas" else 1 if code in "iI" else 0
        need(math.isfinite(planned) and planned>=lower and (planned>0 or short=="Sigmas") and
             (code!="i" or planned<=2147483647) and (code!="I" or planned<=4294967295),
             "SPFC_XISF_ATTESTED_VALUE")
        if code=="f":
            need(planned<=3.402823466e38,"SPFC_XISF_ATTESTED_VALUE")
            planned=struct.unpack("<f",struct.pack("<f",planned))[0]
            need(planned>0,"SPFC_XISF_ATTESTED_VALUE")
        observed=parse_vector(node,raw,end,occupied,code) if type_name.endswith("Vector") else scalar(node,code)
        need(math.isfinite(observed) and observed==planned,"SPFC_XISF_PROPERTY_VALUE")
    return 7


def verified_stage(raw, claim, expected_scope, *, source_sha256, attest_original):
    """Call only with a claim from the trusted process/handoff for this attempt."""
    need(type(claim) is dict and set(claim)=={"schema","scope","fitsSha256","xisfSha256","properties"} and
         claim.get("schema")=="BKL046_ZTF_SPFC_BASELINE_RECEIPT_V1" and claim["scope"]==expected_scope and
         type(claim["fitsSha256"]) is str and type(claim["xisfSha256"]) is str and
         HEX.fullmatch(source_sha256) and claim["fitsSha256"]==source_sha256 and HEX.fullmatch(claim["xisfSha256"]) and
         claim["xisfSha256"]==digest(raw),"SPFC_XISF_STAGE_SCOPE")
    need(attest_original(claim) is True,"SPFC_XISF_STAGE_UNATTESTED")
    return compare_properties(raw,claim["properties"])
