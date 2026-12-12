"""Use the published SALT archive search for public positional metadata."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
import urllib.error
import urllib.request

root=Path(sys.argv[1])
url="https://ssda.saao.ac.za/api"
query="""query DATA_FILES_QUERY($columns: [String!]!, $where: String!, $startIndex: Int, $limit: Int) {
  dataFiles(columns: $columns, where: $where, startIndex: $startIndex, limit: $limit) {
    dataFiles { id metadata { name value } }
    pageInfo { itemsPerPage itemsTotal startIndex }
  }
}"""
columns=["target.name","position.ra","position.dec","telescope.name","instrument.name","instrument_mode.instrument_mode",
         "observation_group.observation_group_id","observation_time.night","observation.data_release",
         "energy.min_wavelength","energy.max_wavelength"]
targets={"ngc1850-salt":(77.168554053,-68.765457977,7/60),"ngc104-control-salt":(6.023625,-72.081283,7/60)}
def fetch(item):
    key,(ra,dec,radius)=item
    where={"AND":[{"WITHIN_RADIUS":{"rightAscensionColumn":"position.ra","declinationColumn":"position.dec",
                                    "rightAscension":ra,"declination":dec,"radius":radius}}]}
    request={"operationName":"DATA_FILES_QUERY","query":query,"variables":{
        "columns":columns,"where":json.dumps(where,separators=(",",":")),"startIndex":0,"limit":250}}
    body=json.dumps(request,separators=(",",":")).encode()
    (root/(key+".query.json")).write_bytes(body)
    result={"endpoint":url,"bodySha256":sha256(body).hexdigest()}
    try:
        try:
            response=urllib.request.urlopen(urllib.request.Request(url,data=body,headers={
                "User-Agent":"DSG-research/1.0","Accept":"application/json","Content-Type":"application/json",
            }),timeout=28)
        except urllib.error.HTTPError as error:
            response=error
        with response as opened:
            raw=opened.read(4*1024**2+1)
            if len(raw)>4*1024**2:
                raise ValueError("SALT response over bound")
            result.update(status=opened.status,mediaType=opened.headers.get_content_type(),
                          bytes=len(raw),sha256=sha256(raw).hexdigest())
        (root/(key+".response")).write_bytes(raw)
        if result["status"]==200:
            reply=json.loads(raw)
            if reply.get("errors"):
                result["graphqlErrors"]=[e["message"] for e in reply["errors"]]
            else:
                found=reply["data"]["dataFiles"]
                result.update(resultCount=len(found["dataFiles"]),serverCount=found["pageInfo"]["itemsTotal"])
    except (OSError,ValueError,TypeError,KeyError) as error:
        result["error"]=str(error)
    return key,result

with ThreadPoolExecutor(max_workers=2) as pool:
    records=dict(pool.map(fetch,targets.items()))
with (root/"salt-accessi.json").open("x",encoding="utf-8",newline="\n") as out:
    json.dump(records,out,sort_keys=True,indent=2)
    out.write("\n")
print(json.dumps(records,sort_keys=True))