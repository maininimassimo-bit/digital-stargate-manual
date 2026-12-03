
from hashlib import sha256
from math import isfinite
from pathlib import Path
from struct import pack,unpack,unpack_from
from xml.etree import ElementTree as ET
import json,sys

WIDTH=64
N=WIDTH*WIDTH
EPSILON=2e-7

def pin(raw):
    return sha256(raw).hexdigest()

def planar(raw):
    assert 16<=len(raw)<=262144,"XISF_BOUNDS"
    magic,length,reserved=unpack_from("<8sII",raw)
    assert magic==b"XISF0100" and reserved==0 and 16+length<len(raw),"XISF_HEADER"
    image,=ET.fromstring(raw[16:16+length]).findall("{*}Image")
    storage,offset,count=image.attrib["location"].split(":")
    offset,count=int(offset),int(count)
    assert (storage,image.get("geometry"),image.get("sampleFormat"),image.get("colorSpace"))==(
        "attachment","64:64:3","Float32","RGB"),"XISF_FORMAT"
    assert "compression" not in image.attrib and image.get("pixelStorage","Planar")=="Planar" and image.get("byteOrder","little")=="little","XISF_STORAGE"
    assert 16+length<=offset and count==12*N and offset+count<=len(raw),"XISF_LOCATION"
    fields=unpack_from(f"<{3*N}f",raw,offset)
    assert all(isfinite(x) and 0<=x<=1 for x in fields),"XISF_RANGE"
    return [fields[i*N:(i+1)*N] for i in range(3)]

def offsets(band,y,x):
    if band==1:
        return [(0,0)] if (y+x)%2 else [(0,-1),(0,1),(-1,0),(1,0)]
    parity=0 if band==0 else 1
    return [(dy,dx) for dy in ([0] if y%2==parity else [-1,1])
                    for dx in ([0] if x%2==parity else [-1,1])]

def measure(raw_codes,observed):
    bands={}
    for i,channel in enumerate("RGB"):
        scale=(7,9,11)[i]
        max_error=0
        blue_only=hidden=ambiguous=0
        for y in range(2,62):
            for x in range(2,62):
                parents=[raw_codes[(y+dy)*WIDTH+x+dx] for dy,dx in offsets(i,y,x)]
                want=sum(parents)/(65535*len(parents))
                actual=observed[i][y*WIDTH+x]
                delta=abs(actual-want)
                assert delta<=EPSILON,"DEBAYER_INTERIOR_ORACLE"
                max_error=max(max_error,delta)
                raw_clip=65535 in parents
                output=actual*scale/10
                ambiguous+=abs(output-1)<=EPSILON*scale/10
                hidden+=raw_clip and output<1
                blue_only+=not raw_clip and output>=1
        assert ambiguous==0,"DEBAYER_THRESHOLD_AMBIGUITY"
        bands[channel]=dict(absoluteTolerance=EPSILON,maxAbsDifference=max_error,
                            rawAncestorBelowOutputCeiling=hidden,outputCeilingWithoutRawAncestor=blue_only,samples=3600)
    return bands


def crosscheck_fits(blob,codes):
    assert len(blob)==11520,"DEBAYER_FITS_SIZE"
    header={}
    for i in range(0,2880,80):
        card=blob[i:i+80].decode("ascii")
        key=card[:8].strip()
        if key=="END":
            break
        assert key and key not in header and card[8:10]=="= ","DEBAYER_FITS_HEADER"
        header[key]=card[10:].strip()
    else:
        raise AssertionError("DEBAYER_FITS_END")
    assert header=={"SIMPLE":"T","BITPIX":"16","NAXIS":"2","NAXIS1":"64","NAXIS2":"64",
                    "BSCALE":"1","BZERO":"32768","BAYERPAT":"'RGGB'","XBAYROFF":"0","YBAYROFF":"0"},"DEBAYER_FITS_METADATA"
    reconstructed=tuple(value+32768 for value in unpack_from(">4096h",blob,2880))
    assert reconstructed==codes,"DEBAYER_FITS_SOURCE_CODES"


def verify(raw_dir,inputs_dir,out_dir):
    fixture=(raw_dir/"fixture.json").read_bytes()
    assert pin(fixture)=="dbf391860818da9a2ff8d37aff814d3aa3c846865d9de22d554dda762f042d24"

    inputs_raw=(inputs_dir/"inputs.json").read_bytes()
    assert pin(inputs_raw)=="4bf4420fdf05a3772babacb96c00e1d1e03456fd6e4fe9a11313cf84e366aacf","DEBAYER_FITS_MANIFEST_PIN"
    inventory=json.loads(inputs_raw)
    assert inventory["sourceManifestSha256"]==pin(fixture)
    rows=[]
    for row,staged in zip(json.loads(fixture)["expectedTiles"],inventory["inputs"],strict=True):
        name=row["member"]
        assert staged["fits"]==Path(name).stem+".fits" and staged["expectedXisf"]==Path(name).stem+"_d.xisf"
        assert staged["sourcePlaneSha256"]==row["sha256"]
        fits_blob=(inputs_dir/staged["fits"]).read_bytes()
        assert pin(fits_blob)==staged["sha256"],"DEBAYER_FITS_PIN"
        raw=(raw_dir/name).read_bytes()
        assert pin(raw)==row["sha256"]
        codes=unpack("<4096f",raw)
        crosscheck_fits(fits_blob,codes)
        product=out_dir/staged["expectedXisf"]
        output=product.read_bytes()
        bands=measure(codes,planar(output))
        for band,result in bands.items():
            assert result["rawAncestorBelowOutputCeiling"]==row["expected"][band]["cfaOnly"]
            assert result["outputCeilingWithoutRawAncestor"]==row["expected"][band]["normalizationOnly"]
        rows.append(dict(name=product.name,sha256=pin(output),bands=bands))
    assert {p.name for p in out_dir.iterdir()}=={r["name"] for r in rows}
    return dict(schema="BKL046_M8M20_RGB_DEBAYER_COMPARISON_V1",sourceManifestSha256=pin(fixture),rows=rows,
                scope="Float32 bilinear output and offline controlled scale",attestsNativeExecution=False)

if __name__=="__main__":
    print(json.dumps(verify(*map(Path,sys.argv[1:])),sort_keys=True,separators=(",",":")))


