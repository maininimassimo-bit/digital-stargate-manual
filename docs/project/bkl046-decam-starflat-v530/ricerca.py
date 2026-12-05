import hashlib
import json
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

here = Path(__file__).parent
provenance = here.parent / "BKL046-DECam-S12-provenienza-InstCal-v527"
raw = (provenance / "riscontro.json").read_bytes()
sha = lambda v: hashlib.sha256(v).hexdigest()
if sha(raw) != "e71e109d129f74cf30413291dc212e40528102c1e41daabda313be09f1ce4fec":
    raise ValueError("Provenienza InstCal difforme")
rows = json.loads(raw)["scienceHeaders"]
name, = {row["starfil"] for row in rows}
stem = name.removesuffix("_ci_23.fits")
if stem == name or len(rows) != 6:
    raise ValueError("Identita STARFIL difforme")
date = [["dateobs_center","2021-02-22T00:00:00","2021-03-03T00:00:00"]]
specs = {
    "original": [["original_filename",stem,"icontains"]],
    "archive": [["archive_filename",stem,"icontains"]],
    "star-date": [["obs_type","star flat"], *date],
    "masters-date": [["proc_type","mastercal"],["prod_type","image"], *date],
}
fields = ["md5sum","archive_filename","original_filename","dateobs_center","release_date","proc_type","prod_type","obs_type","ifilter"]
take = sys.argv[1:] == ["--acquire"]


def get(item):
    key, conditions = item
    query = {"search":[["instrument","decam"], *conditions],"outfields":fields}
    path = here / (key+".reply.json")
    error_path = here / (key+".error.json")
    if take and not path.exists() and not error_path.exists():
        req = urllib.request.Request("https://astroarchive.noirlab.edu/api/adv_search/find/?rectype=file&limit=250",
                                     data=json.dumps(query,sort_keys=True).encode(),
                                     headers={"Content-Type":"application/json"})
        try:
            with urllib.request.urlopen(req,timeout=22) as reply:
                content = reply.read(4*1024*1024+1)
        except (urllib.error.HTTPError, TimeoutError) as err:
            original = {"query":query,"error":type(err).__name__,"code":getattr(err,"code",None)}
            error_path.write_text(json.dumps(original,sort_keys=True),encoding="utf-8")
        else:
            if len(content)>4*1024*1024:
                raise ValueError("Risposta sopra limite")
            with path.open("xb") as file:
                file.write(content)
    if error_path.exists():
        failure = json.loads(error_path.read_bytes())
        if failure["query"] != query:
            raise ValueError("Richiesta difforme")
        return {"queryId":key,"status":"REQUEST_FAILED","error":failure["error"],"httpCode":failure["code"]}
    content = path.read_bytes()
    candidates = json.loads(content)
    if candidates[0]["PARAMETERS"]["json_payload"] != query or len(candidates)>250:
        raise ValueError("Risposta difforme o troncata")
    public = [{"archiveName":Path(c["archive_filename"]).name,
               "originalName":Path(c["original_filename"]).name if c["original_filename"] else None,
               "archiveMd5":c["md5sum"],"observationType":c["obs_type"],"filter":c["ifilter"]}
              for c in candidates[1:] if c["release_date"] and str(c["release_date"])[:10] <= "2026-12-02"]
    exact = [r for r in public if any((n or "").split(".fits")[0] in {stem,stem+"_ci",stem+"_ci_23"}
                                    for n in (r["archiveName"],r["originalName"]))]
    return {"queryId":key,"status":"READ","replySha256":sha(content),"rows":len(candidates)-1,
            "exactNameMatches":exact,"publicCandidates":public}


with ThreadPoolExecutor(max_workers=4) as pool:
    entries=list(pool.map(get,specs.items()))
print(json.dumps({"schema":"BKL046_DECAM_STARFLAT_PUBLIC_CATALOGUE_V1",
                  "starfil":name,"boundVisits":len(rows),"queries":entries,
                  "scientificClosure":False},indent=2,sort_keys=True))
