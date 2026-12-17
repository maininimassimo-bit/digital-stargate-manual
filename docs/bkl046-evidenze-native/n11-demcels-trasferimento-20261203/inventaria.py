from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import urlopen
import xml.etree.ElementTree as ET


def main():
    directory=Path(sys.argv[1])
    centers={"N11F":[74.14583333333333,-66.53444444444445],
             "N11B":[74.2,-66.405],"N11C":[74.44166666666666,-66.46],
             "N11E":[74.55,-66.36055555555555]}
    protocol=dict(schema="BKL046_N11_DEMCELS_TRANSFER_PROTOCOL_V1",centers=centers,
                  coordinatesSource="https://doi.org/10.1093/mnras/stv2773",
                  apertureRadiiArcsec=[3,5],radiusAnnulusArcsec=[6,8],gridArcsec=.25,
                  minimumCommonFraction=.5,trainingPixel30Dor=[224,288],refitOnN11=False)
    (directory/"protocollo.json").write_text(json.dumps(protocol,indent=2)+"\n",encoding="utf-8")
    def inventory(item):
        label,(ra,dec)=item
        url="https://datalab.noirlab.edu/sia/demcels_dr1?"+urlencode({"POS":f"{ra},{dec}","SIZE":"0.02,0.02","FORMAT":"image/fits"})
        cached=directory/(label+"-listing.xml")
        if cached.exists():
            raw=cached.read_bytes()
        else:
            with urlopen(url,timeout=22) as reply:
                raw=reply.read(4*1024*1024+1)
            if len(raw)>4*1024*1024:
                raise ValueError(f"Oversize response {label}")
            cached.write_bytes(raw)
        doc=ET.fromstring(raw)
        fields=[f.attrib for f in doc.findall(".//{*}FIELD")]
        urls=[]
        for row in doc.findall(".//{*}TR"):
            vals=[v.text or "" for v in row.findall("{*}TD")]
            links=[v for v in vals if v.startswith("https://datalab.noirlab.edu/svc/cutout?")]
            names=[f for link in links for f in parse_qs(urlsplit(link).query).get("siaRef",[])]
            files=[v for v in names if re.fullmatch(r"LMC_c\d+_T\d+\.(?:N662\.t030|r\.t008|r\.t060|ha_sub_r)\.dr01\.fits",v)]
            urls.extend(files)
        return label,dict(query=url,sha256=sha256(raw).hexdigest(),products=sorted(set(urls)),columns=fields)
    with ThreadPoolExecutor(max_workers=4) as pool:
        report=dict(pool.map(inventory,centers.items()))
    (directory/"inventario.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    for label,row in report.items():
        print(label,row["products"])


if __name__=="__main__":
    main()
