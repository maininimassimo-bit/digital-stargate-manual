"""Bind FITS/XISF DQ metadata to the independently pinned MARS input scope."""
import re
import struct
import xml.etree.ElementTree as ET

NS="{http://www.pixinsight.com/xisf}"
KEYS=("DSGDQAL","DSGDQPL","DSGDQSH","DSGSCSH")
HEX=re.compile(r"[a-f0-9]{64}")


def need(condition,message):
    if not condition:
        raise ValueError(message)


def validate_policy(expected):
    need(type(expected) is dict and set(expected)==set(KEYS) and
         expected["DSGDQAL"]==2050 and type(expected["DSGDQAL"]) is int and
         all(isinstance(expected[k],str) and HEX.fullmatch(expected[k]) for k in KEYS[1:]),
         "MARS_DQ_POLICY_CONTEXT")


def fits_policy(header,expected):
    validate_policy(expected)
    cards=list(header.cards)
    for name in KEYS:
        values=[card.value for card in cards if card.keyword==name]
        need(len(values)==1,"MARS_DQ_FITS_CARD_COUNT")
        need(type(values[0]) is type(expected[name]) and values[0]==expected[name],"MARS_DQ_FITS_POLICY")


def xisf_policy(raw,expected):
    validate_policy(expected)
    need(type(raw) is bytes and 16<len(raw)<=160*1024**2 and raw[:8]==b"XISF0100","MARS_DQ_XISF_HEADER")
    count,flags=struct.unpack_from("<II",raw,8)
    end=16+count
    need(flags==0 and 1<=count<=2*1024**2 and end<len(raw),"MARS_DQ_XISF_BOUNDS")
    header=raw[16:end].decode("utf-8")
    need("<!" not in header,"MARS_DQ_XISF_MARKUP")
    root=ET.fromstring(header)
    images=root.findall(NS+"Image")
    need(root.tag==NS+"xisf" and root.get("version")=="1.0" and len(images)==1,"MARS_DQ_XISF_SCOPE")
    image,=images
    need(image.get("geometry")=="3072:3080:1" and image.get("sampleFormat")=="Float32","MARS_DQ_XISF_PROFILE")
    tag=NS+"FITSKeyword"
    for name in KEYS:
        own=[node for node in image.findall(tag) if node.get("name","").upper()==name]
        all_named=[node for node in root.iter(tag) if node.get("name","").upper()==name]
        need(len(own)==len(all_named)==1,"MARS_DQ_XISF_CARD_COUNT")
        node,=own
        need(set(node.attrib).issubset({"name","value","comment"}) and not list(node) and
             not (node.text or "").strip() and node.get("name")==name,"MARS_DQ_XISF_CARD_FORMAT")
        value=node.get("value","").strip()
        if name=="DSGDQAL":
            need(value==str(expected[name]),"MARS_DQ_XISF_POLICY")
        else:
            need(value=="'"+expected[name]+"'","MARS_DQ_XISF_POLICY")
    return len(KEYS)
