"""Index ESO FITS extensions with bounded byte ranges, without loading pixel arrays."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BufferedIOBase
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request,urlopen
import json
import sys
import xml.etree.ElementTree as ET


def verified(path,digest):
    data = path.read_bytes()
    if sha256(data).hexdigest()!=digest:
        raise ValueError(f"Hash mismatch: {path}")
    return data


root = Path(__file__).parent
authority = "9bd884ec39eb26fb5ef99e1eb58332a511347fdea5f7437932101b0f21d72828"
plan = json.loads(verified(root/"protocollo.json",authority))
probes = json.loads(verified(root/"probe.json",plan["rangeProbeSha256"]))
sys.path.insert(0,sys.argv[1])
from astropy.io import fits


class RangeFile(BufferedIOBase):
    def __init__(self,url,size):
        self.url = url
        self.length = size
        self.offset = 0
        self.offset_cache = -1
        self.cache = b""
        self.total_fetched = 0
        self.requests = 0

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.offset

    def seek(self,offset,whence=0):
        destination = {0:0,1:self.offset,2:self.length}[whence]+offset
        if destination<0:
            raise OSError("Negative seek")
        self.offset = destination
        return destination

    def read(self,size=-1):
        if size<0:
            raise OSError("Unbounded read refused")
        if size>65536:
            raise OSError("Excessive metadata read refused")
        length = max(0,min(self.length-self.offset,size))
        if length == 0:
            return b""
        if not (self.offset_cache<=self.offset and self.offset+length<=self.offset_cache+len(self.cache)):
            first = self.offset
            last = min(self.length-1,first+max(28800,length)-1)
            req = Request(self.url,headers={"Range":f"bytes={first}-{last}","Accept-Encoding":"identity"})
            with urlopen(req,timeout=20) as res:
                if res.status!=206 or res.geturl()!=self.url or res.headers.get("Content-Range")!=f"bytes {first}-{last}/{self.length}":
                    raise OSError("Unexpected HTTP range response")
                data = res.read(last-first+2)
            if len(data)!=last-first+1:
                raise OSError("Truncated metadata range")
            self.offset_cache,self.cache = first,data
            self.total_fetched += len(data)
            self.requests += 1
        start = self.offset-self.offset_cache
        self.offset += length
        return self.cache[start:start+length]

    def readinto(self,buffer):
        value = self.read(len(buffer))
        buffer[:len(value)] = value
        return len(value)


def companion(ref,science_url):
    url = "https://archive.eso.org/datalink/links?ID="+quote("ivo://eso.org/ID?"+ref,safe="")
    with urlopen(url,timeout=20) as res:
        data = res.read(1000001)
    if len(data)>1000000:
        raise ValueError("Oversize DataLink response")
    links = {}
    for row in ET.fromstring(data).findall(".//{*}TR"):
        cells = [x.text for x in row.findall("{*}TD")]
        if len(cells)>=8 and cells[4] in ("#this","#auxiliary"):
            if cells[4] in links:
                raise ValueError("Ambiguous DataLink relation")
            links[cells[4]] = cells[1]
    expected = "https://dataportal.eso.org/dataPortal/file/"+plan["weights"][ref]
    if links != {"#this":science_url,"#auxiliary":expected}:
        raise ValueError("Science-confidence binding changed")
    leaf = ref.replace(":","-")+".xml"
    (root/leaf).write_bytes(data)
    return leaf,sha256(data).hexdigest()


def index(probe):
    ref = probe["id"]
    url = "https://dataportal.eso.org/dataPortal/file/"+ref
    if probe["status"]!=206 or probe["finalUrl"]!=url or not probe["fits"]:
        raise ValueError("Unverified product URL")
    total = int(probe["range"].split("/")[-1])
    images = {}
    with RangeFile(url,total) as reader:
        if sha256(reader.read(28800)).hexdigest()!=probe["sha256"]:
            raise ValueError("FITS prefix changed")
        reader.seek(0)
        with fits.open(reader,memmap=False,do_not_scale_image_data=True) as hdus:
            header = hdus[0].header
            for ext in hdus[1:]:
                shape = ext.shape
                if shape != (4100,2048):
                    raise ValueError(f"Unexpected detector array: {ref} {ext.name}")
                info = ext.fileinfo()
                cards = ext.header.tostring(sep="\n",endcard=True,padding=False)
                images[ext.name] = {"shape":list(shape),"header":cards,
                                    "offsetHeader":info["hdrLoc"],"offsetData":info["datLoc"],
                                    "dataSpan":info["datSpan"]}
            if len(images)!=32:
                raise ValueError("CCD roster incomplete or duplicate")
            result = {"id":ref,"fileSize":total,"filter":header.get("FILTER"),"dateObs":header.get("DATE-OBS"),
                      "extensions":images,"bytesFetched":reader.total_fetched,"requests":reader.requests}
    if ref in plan["weights"]:
        result["datalinkXml"],result["datalinkSha256"] = companion(ref,url)
    return result


with ThreadPoolExecutor(max_workers=5) as pool:
    records = list(pool.map(index,probes))
path = Path(sys.argv[2])
with path.open("x", encoding="utf-8", newline="\n") as out:
    json.dump({"protocolSha256":authority,"products":records},out,sort_keys=True,allow_nan=False)
    out.write("\n")
print("EXTENSIONS",sum(len(p["extensions"]) for p in records),"BYTES_FETCHED",sum(p["bytesFetched"] for p in records))

