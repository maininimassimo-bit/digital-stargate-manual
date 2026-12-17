from hashlib import sha256
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.request import Request,urlopen
import json
import sys


def verified(path,digest):
    data = path.read_bytes()
    if sha256(data).hexdigest()!=digest:
        raise ValueError(f"Hash mismatch: {path}")
    return data


root = Path(__file__).parent
authority = "fa9ae87d247f57d6866c09fa69aada94e6faf6590ae545ff8153c61b3e351472"
plan = json.loads(verified(root/"protocollo-confidenza.json",authority))
geometry = json.loads(verified(root/"riscontro.json",plan["geometryReportSha256"]))
driver = root/"misura.py"
source = verified(driver,plan["geometryEngineSha256"]).decode("utf-8")
env = {"__file__":str(driver)}
saved = sys.argv
try:
    sys.argv = [str(driver),*saved[1:9],geometry["headerIndexSha256"]]
    exec(compile(source[:source.index("\ncoverage = ")],str(driver),"exec"),env)
finally:
    sys.argv = saved

np,fits,WCS = (env[k] for k in ("np","fits","WCS"))
candidate, = [c for c in geometry["candidatePairs"] if c["nativeSameChip"]["supportCouldQualify"]]
native = set(map(tuple,candidate["strictSameChipAddedTilesXY"]))
ids = np.array([i for i,c in enumerate(env["centres"]) if tuple(c) in native])
if len(ids)!=9:
    raise ValueError("Nine candidate cells expected")
positions = env["positions"][ids]
rows_path = Path(sys.argv[9])
rows_path.mkdir()
products = env["by_id"]


def read_band(ref):
    confidence = env["plan"]["weights"][ref]
    product = products[ref]
    weights = products[confidence]
    url = "https://dataportal.eso.org/dataPortal/file/"+confidence
    tile_chip = np.full((len(ids),25),-1,dtype=int)
    values = np.full(tile_chip.shape,-1,dtype=int)
    sources = []
    for name,item in product["extensions"].items():
        header = fits.Header.fromstring(item["header"],sep="\n")
        x,y = WCS(header).celestial.world_to_pixel(positions)
        finite = np.isfinite(x)&np.isfinite(y)
        px,py = (np.rint(np.where(finite,a,0)).astype(int) for a in (x,y))
        h,w = item["shape"]
        inside = finite&(px>=0)&(py>=0)&(px<w)&(py<h)
        if not inside.any():
            continue
        if np.any((tile_chip>=0)&inside):
            raise ValueError(f"Overlapping native reference CCDs: {ref}")
        entry = weights["extensions"][name]
        native_header = fits.Header.fromstring(entry["header"],sep="\n")
        if native_header["XTENSION"]!="IMAGE" or native_header["BITPIX"]!=16 or native_header.get("BZERO",0)!=0 or (
                native_header.get("BSCALE",1)!=1 or "BLANK" in native_header or entry["shape"] != [h,w]):
            raise ValueError("Confidence HDU is incompatible with direct range decoding")
        high,low = int(py[inside].max()),int(py[inside].min())
        off = entry["offsetData"]
        first,last = off+low*w*2,off+(high+1)*w*2-1
        if not off<=first<=last<off+(h*w*2):
            raise ValueError("Confidence request outside native image")
        expected = f"bytes {first}-{last}/{weights['fileSize']}"
        req = Request(url,headers={"Range":f"bytes={first}-{last}","Accept-Encoding":"identity"})
        with urlopen(req,timeout=25) as res:
            if res.status!=206 or res.geturl()!=url or res.headers.get("Content-Range")!=expected:
                raise ValueError("Unexpected confidence range response")
            data = res.read(last-first+2)
        if len(data)!=last-first+1:
            raise ValueError("Confidence range has unexpected length")
        chip_id = int(name.split("#")[1])
        leaf = confidence.replace(":","-")+f"-CCD-{chip_id}-{low}-{high}.bin"
        with (rows_path/leaf).open("xb") as writer:
            writer.write(data)
        native = np.frombuffer(data,dtype=">i2").reshape(high-low+1,w)
        tile_chip[inside] = chip_id
        values[inside] = native[py[inside]-low,px[inside]]
        sources.append({"confidence":confidence,"chip":chip_id,"contentRange":expected,"leaf":leaf,
                        "bytes":len(data),"sha256":sha256(data).hexdigest()})
    return tile_chip,values,sources


with ThreadPoolExecutor(max_workers=2) as pool:
    ha,red = pool.map(read_band,(candidate["ha"],candidate["r"]))
same = (ha[0]>=0)&(ha[0]==red[0])
good = same&(ha[1]>=90)&(red[1]>=90)
records = []
for k,i in enumerate(ids):
    samples = int(np.count_nonzero(same[k]))
    if samples<20:
        raise ValueError("Native geometry closure differs")
    eligible = int(np.count_nonzero(good[k]))
    records.append({"centerXY":env["centres"][i].astype(int).tolist(),"sector":int(env["zones"][i]),
                    "sameChipSamples":samples,"confidenceSamples":eligible,"qualifiesByConfidence":eligible>=20})
recovered = sum(x["qualifiesByConfidence"] for x in records)
report = {"schema":plan["schema"],"protocolSha256":authority,"candidate":{"ha":candidate["ha"],"r":candidate["r"]},
          "frozenCells":154,"originalMeasuredCells":115,"candidateRows":records,"maxUnionAfterConfidence":115+recovered,
          "confidenceOnlyCouldQualify":recovered==9,"rawRanges":ha[2]+red[2],"sciencePixelsRead":False,
          "maskApplied":False,"nativeExecutions":0,"scientificClosures":0}
with Path(sys.argv[8]).open("x", encoding="utf-8", newline="\n") as writer:
    writer.write(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n")

