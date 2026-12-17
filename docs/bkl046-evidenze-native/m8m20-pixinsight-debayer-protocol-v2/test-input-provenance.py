
import json,runpy,sys
from pathlib import Path
from struct import unpack
from hashlib import sha256
raw,staged,output,verifier=map(Path,sys.argv[1:])
m=runpy.run_path(str(verifier))
verify=m["verify"]
cross=m["crosscheck_fits"]
fixture=json.loads((raw/"fixture.json").read_bytes())
first=fixture["expectedTiles"][0]["member"]
name=Path(first).stem+".fits"
sample=unpack("<4096f",(raw/first).read_bytes())
for row in fixture["expectedTiles"]:
    path=row["member"]
    cross((staged/(Path(path).stem+".fits")).read_bytes(),unpack("<4096f",(raw/path).read_bytes()))
a=bytearray((staged/name).read_bytes())
a[2881]^=1
try:
    cross(a,sample)
except AssertionError as e:
    assert str(e)=="DEBAYER_FITS_SOURCE_CODES"
else:
    raise AssertionError("mutated code accepted")
(staged/name).write_bytes(a)
manifest=staged/"inputs.json"
data=json.loads(manifest.read_bytes())
data["inputs"][0]["sha256"]=sha256(a).hexdigest()
manifest.write_text(json.dumps(data,sort_keys=True,separators=(",",":"))+"\n",encoding="utf-8")
try:
    verify(raw,staged,output)
except AssertionError as e:
    assert str(e)=="DEBAYER_FITS_MANIFEST_PIN"
else:
    raise AssertionError("staged manifest and FITS jointly substituted")
print(json.dumps(dict(rawInputCodesVerified=24576,tamperedFitsRefused=True,
                      jointlySubstitutedManifestRefused=True,nativeExecution=False),sort_keys=True))

