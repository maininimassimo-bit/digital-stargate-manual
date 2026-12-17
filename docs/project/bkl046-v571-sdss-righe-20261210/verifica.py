"""Reconcile the six archived v1.146 wavelengths with the official SDSS tables."""

import argparse
from decimal import Decimal
from hashlib import file_digest,sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import urlsplit
from urllib.request import Request,urlopen
from zipfile import ZipFile


CAPSULE_SHA = "16276ed6372b09cec3f600cb0a0f77359b95c47c6367b42d98e0dd09d4d345fd"
SCOPE_SHA = "3fe2179e4a605f58d282f3b1f0008ceef4c04c45494111de8d22d2b331c7a2da"
EMBEDDED_SHA = "62c7db522c0f8ab0b940bd64f7d6ad3fbcfa8f424b1fd4606a4d9430e6e3f4d6"
URLS = {
    "DR3":"https://classic.sdss.org/dr3/products/spectra/vacwavelength.php",
    "DR19":"https://sdss.org/dr19/tutorials/conversions/",
}
DECIMAL = re.compile(r"[0-9]{4}\.[0-9]+")


def digest(raw):
    return sha256(raw).hexdigest()


def objects(value):
    if isinstance(value,dict):
        yield value
        value=value.values()
    elif not isinstance(value,list):
        return
    for child in value:
        yield from objects(child)


def embedded(scope,capsule):
    with scope.open("rb") as stream:
        if file_digest(stream,"sha256").hexdigest()!=SCOPE_SHA:
            raise ValueError("Frozen scope differs")
    with capsule.open("rb") as stream:
        if file_digest(stream,"sha256").hexdigest()!=CAPSULE_SHA:
            raise ValueError("Frozen capsule differs")
    with ZipFile(scope) as archive:
        ranking=json.loads(archive.read("perimetro-locale.json"))["embeddedReports"]
    row=next(row for row in ranking if row["id"]=="embedded/635")
    with ZipFile(capsule) as archive, archive.open("objects/Conoscenza-PixInsight-v1.146.json") as entry:
        entry.seek(row["start"])
        raw=entry.read(row["endExclusive"]-row["start"])
    if digest(raw)!=EMBEDDED_SHA:
        raise ValueError("Embedded report differs")
    (source,)=(value for value in objects(json.loads(raw,parse_float=Decimal))
               if value.get("url")==URLS["DR3"] and "sourceRows" in value)
    if source["wavelengthUnitInTable"] not in {"angstrom","angstroms","Angstrom","Angstroms","Å"}:
        raise ValueError("Unexpected archived wavelength unit")
    data=source["sourceRows"]
    if len(data)!=6:
        raise ValueError("Unexpected archived line count")
    for item in data:
        for quantity in ("air","vacuum"):
            error=abs(Decimal(item[quantity+"Angstrom"])/10-Decimal(item[quantity+"Nm"]))
            if error>Decimal("0.0000000001"):
                raise ValueError("Archived unit conversion differs")
    return [(line_key(item["line"]),Decimal(item["airAngstrom"]),Decimal(item["vacuumAngstrom"])) for item in data]


def line_key(text):
    return re.sub(r"[^a-z0-9]","",text.casefold())


def compare(archived,public):
    differences=[]
    count=0
    for label,air,vacuum in archived:
        family=re.sub(r"[0-9]{4}$","",label)
        if label!=family and int(label[-4:])!=round(air):
            raise ValueError("Archived nominal wavelength suffix differs")
        candidates=[(a,v) for name,a,v in public if name==family]
        if (air,vacuum) in candidates:
            count+=1
        elif len(candidates)==1:
            current_air,current_vacuum=candidates[0]
            differences.append({"line":family,"archivedMinusPublicAirAngstrom":str(air-current_air),
                                "archivedMinusPublicVacuumAngstrom":str(vacuum-current_vacuum)})
        else:
            raise ValueError("Ambiguous published transition")
    return count,differences


class TableRows(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack=[]
        self.rows=[]

    def handle_starttag(self,tag,attrs):
        if tag=="tr":
            self.stack.append([])
        elif tag in {"td","th"} and self.stack:
            self.stack[-1].append("")

    def handle_data(self,data):
        if self.stack and self.stack[-1]:
            self.stack[-1][-1]+=data

    def handle_endtag(self,tag):
        if tag=="tr" and self.stack:
            self.rows.append([cell.strip() for cell in self.stack.pop()])


def source_page(url):
    request=Request(url,headers={"User-Agent":"DigitalStarGate-sdss-reproducibility/1.0"})
    with urlopen(request,timeout=25) as page:
        final=urlsplit(page.url)
        if final.scheme!="https" or final.hostname!=urlsplit(url).hostname:
            raise ValueError("Unexpected SDSS redirect")
        payload=page.read(2*1024*1024+1)
        if len(payload)>2*1024*1024:
            raise ValueError("SDSS document exceeds the read limit")
        encoding=page.headers.get_content_charset() or "utf-8"
    parser=TableRows()
    parser.feed(payload.decode(encoding,errors="replace"))
    rows=[(line_key(a),Decimal(b),Decimal(c)) for a,b,c in
          (line for line in parser.rows if len(line)==3)
          if DECIMAL.fullmatch(b) and DECIMAL.fullmatch(c)]
    if len(rows)!=8 or len(set(rows))!=8:
        raise ValueError("Unexpected public wavelength table")
    normalized="\n".join("|".join(map(str,row)) for row in rows).encode("ascii")
    return rows,{"url":url,"tableSha256":digest(normalized),"rows":len(rows)}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("scope","first","second","output"):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    archived=embedded(args.scope,args.first)
    if len(set(archived))!=6 or archived!=embedded(args.scope,args.second):
        raise ValueError("Comparison across archived replicas differs")
    matches={}
    for release,url in URLS.items():
        rows,metadata=source_page(url)
        count,differences=compare(archived,rows)
        matches[release]={**metadata,"exactNumericMatches":count,"differences":differences}
    if matches["DR3"]["exactNumericMatches"]!=6:
        raise ValueError("Archived values do not match the cited SDSS table")
    result={"schema":"BKL046_V571_SDSS_WAVELENGTH_VALUES_V1","embeddedReportSha256":EMBEDDED_SHA,
            "capsuleSha256":CAPSULE_SHA,"archiveCopiesVerified":2,"embeddedRowsVerified":6,
            "unitConversionsVerified":12,"publicTables":matches,"capsuleDistributionCleared":False,
            "publisherInvoked":False}
    with args.output.open("x",encoding="utf-8",newline="\n") as out:
        out.write(json.dumps(result,indent=2,sort_keys=True)+"\n")


if __name__=="__main__":
    main()
