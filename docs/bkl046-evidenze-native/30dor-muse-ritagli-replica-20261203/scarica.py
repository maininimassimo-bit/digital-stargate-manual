from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import urlopen


def main():
    directory=Path(sys.argv[1])
    sources={"A818":"ADP.2016-07-14T14:17:17.818","A785":"ADP.2016-07-14T14:17:17.785",
             "C003":"ADP.2016-07-19T11:27:31.003","C037":"ADP.2016-07-19T11:27:31.037",
             "C987":"ADP.2016-07-19T11:27:30.987","C057":"ADP.2016-07-19T11:27:31.057"}
    def fetch(item):
        label,name=item
        params=urlencode(dict(ID="ivo://eso.org/ID?"+name,POS="CIRCLE 84.64284925734249 -69.10196717518609 0.003",BAND="6.535e-7 6.61e-7"))
        url="https://dataportal.eso.org/dataPortal/soda/sync?"+params
        try:
            with urlopen(url,timeout=42) as response:
                payload=response.read(12*1024*1024+1)
            if len(payload)>12*1024*1024 or not payload.startswith(b"SIMPLE  =") or len(payload)%2880:
                raise ValueError(f"{label}: not a complete FITS: {payload[:170]!r}")
            leaf=label+"-cutout.fits"
            with (directory/leaf).open("xb") as out:
                out.write(payload)
            return dict(label=label,archiveId=name,url=url,bytes=len(payload),sha256=sha256(payload).hexdigest(),leaf=leaf)
        except (OSError,ValueError) as error:
            return dict(label=label,archiveId=name,url=url,error=str(error))
    with ThreadPoolExecutor(max_workers=4) as pool:
        result=list(pool.map(fetch,sources.items()))
    with (directory/"acquisizione.json").open("x", encoding="utf-8") as out:
        json.dump(result,out,indent=2)
        out.write("\n")
    for row in result:
        print(row)


if __name__=="__main__":
    main()
