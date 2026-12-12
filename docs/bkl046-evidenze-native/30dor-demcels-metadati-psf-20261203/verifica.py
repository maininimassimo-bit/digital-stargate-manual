"""Inventory single-extension DeMCELS cutouts and the SIA PSF-related fields."""
from hashlib import file_digest,sha256
import json
from pathlib import Path
import sys
from urllib.parse import parse_qs,urlsplit
from urllib.request import urlopen
import xml.etree.ElementTree as ET

runtime, root, output = map(Path, sys.argv[1:])
sys.path.insert(0,str(runtime))
from astropy.io import fits

final = root/"BKL046-30Dor-DeMCELS-candidato-fondo-20261203"
raw = root/"BKL046-30Dor-DeMCELS-continuuum-20261203"
manifests = []
for folder,digest in ((final,"fb04e426019110df544880096925a03164d139aaf2628c90126389aa6838059b"),
                      (raw,"12c3dc64597fdc6fde23bea332d0d42268f0b60b2e8324bb3598587024c05ef4")):
    value=(folder/"ingressi.json").read_bytes()
    assert sha256(value).hexdigest()==digest
    manifests.append(json.loads(value))
query=manifests[0]["query"]
assert query==manifests[1]["query"]
xml_path=output.parent/"risposta-sia.xml"
if xml_path.exists():
    xml=xml_path.read_bytes()
else:
    with urlopen(query,timeout=30) as response:
        xml=response.read(8388609)
    assert len(xml)<8388609
    with xml_path.open("xb") as stream:
        stream.write(xml)
doc=ET.fromstring(xml)
assert not any(item.get("value") in ("ERROR","OVERFLOW") for item in doc.findall(".//{*}INFO"))
fields=[item.attrib for item in doc.findall(".//{*}FIELD")]
columns=[field["name"] for field in fields]
keys=("seeing","fwhm","elliptic","prodtype","proctype","magzero","exptime","airmass","photflag")
by_file={}
for tr in doc.findall(".//{*}TR"):
    item=dict(zip(columns,((td.text or "").strip() for td in tr.findall("{*}TD")),strict=True))
    file,=parse_qs(urlsplit(item["access_url"]).query)["siaRef"]
    assert file not in by_file
    by_file[file]={key:item[key] for key in keys}
rows=[]
for folder,manifest in zip((final,raw),manifests,strict=True):
    for asset in manifest["assets"]:
        file=asset["name"]
        p=folder/file
        assert p.stat().st_size==asset["bytes"]
        with p.open("rb") as stream:
            assert file_digest(stream,"sha256").hexdigest()==asset["sha256"]
        with fits.open(p,memmap=True) as hdus:
            header=[dict(key=card.keyword,value=str(card.value)) for h in hdus for card in h.header.cards
                    if any(term in card.keyword for term in
                           ("SEE","PSF","FWHM","COMB","KERN","BUNIT","NEXP","CONV","WEIGHT"))]
            rows.append(dict(file=file,sha256=asset["sha256"],scienceHdus=[h.name for h in hdus],
                             header=header,sia=by_file[file]))

with output.open("x", encoding="utf-8", newline="\n") as stream:
    json.dump(dict(schema="BKL046_DEMCELS_SIA_PSF_INVENTORY_V1", query=query,
                   siaSha256=sha256(xml).hexdigest(), siaProducts=sorted(by_file),
                   siaFields=[field for field in fields if field["name"] in keys],
                   rows=rows, kernelQualified=False, nativeExecutions=0),
              stream,sort_keys=True,indent=2,allow_nan=False)
    stream.write("\n")
