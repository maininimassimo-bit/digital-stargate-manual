"""Stage pinned public DECam FITS on physical storage and freeze a draft plan."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile

ROOT=Path("O:/")
PHYSICAL=Path("U:/coordinatore-r4-bkl046")
ASSETS=PHYSICAL/"BKL046-MARS-DECam-ingressi-piano-20261203"
MARS=PHYSICAL/"MARS-DR2-download/MARS-DR2-1.0.3-s08.xmars"

def require(value,error):
    if not value:
        raise ValueError(error)

def raw(p,expected):
    data=p.read_bytes()
    require(sha256(data).hexdigest()==expected,"DECam source hash: "+p.name)
    return data

def canonical(value):
    return json.dumps(value,ensure_ascii=True,allow_nan=False,sort_keys=True,separators=(",",":")).encode("ascii")

def prepare():
    sys.path.insert(0,"O:/BKL046-GaiaXPy-API-v571/site-273")
    from astropy.io import fits
    package=ROOT/"BKL046-MARS-DECam-descrittore-Gaia-v3/descrittore-candidato-Gaia-v3.json"
    descriptor_pin="87de96a7244cae86df004de20f01e372c4c9ccc5421d292d11b8cec9c3fe5b32"
    descriptor=json.loads(raw(package,descriptor_pin))
    profile=ROOT/"BKL046-MARS-DECam-profilo-Gaia-XSPD-20261203"
    settings_pin="55c171780d681dc0d0fa22be3b07ce30d022340a682757ce6b536c09e59fa7dd"
    settings=json.loads(raw(profile/"settings-candidata.json",settings_pin))
    opened=json.loads((profile/"riscontro.json").read_bytes())
    sentinels=json.loads(raw(ROOT/"BKL046-MARS-DECam-XISF-integrita-v1/sentinelle.json",
                             "77e75c52577f1e7aa335a360e7ba1bd8a022a39a3a1c19d0e0a9b394d7c7079b"))
    mars=descriptor["runtime"]["MARS"]
    require(MARS.stat().st_size==mars["byteLength"],"DECam MARS size")
    inputs={}
    archive="BKL046-MARS-DECam-GaiaXP-v1.zip"
    payload=raw(ROOT/"BKL046-MARS-DECam-GaiaXP-v1"/archive,descriptor["archives"][archive])
    fields={}
    with ZipFile(BytesIO(payload)) as z:
        for member in descriptor["members"]:
            if member["archive"]!=archive: continue
            field=member["label"]
            name=Path(member["name"]).name
            pixels=z.read(member["name"])
            require(sha256(pixels).hexdigest()==member["sha256"],"DECam FITS source hash")
            samples=sentinels["fields"][field]["samples"]
            with fits.open(BytesIO(pixels),checksum=True,memmap=False) as stack:
                hdu=stack[0]
                require(len(stack)==1 and hdu.verify_checksum()==1 and hdu.verify_datasum()==1 and
                        hdu.header["BITPIX"]==-32 and hdu.data.shape==(4094,2046),"DECam FITS checksum or geometry")
                require(all(float(hdu.data[y,x])==value for x,y,value in samples),"DECam FITS samples")
            inputs[name]=pixels
            fields[field]=dict(fits=dict(path=(ASSETS/name).as_posix(),sha256=member["sha256"],byteLength=len(pixels)),
                samples=samples,grayFilterName=settings["spectralBinding"]["grayFilterName"],
                deviceQECurveName=settings["spectralBinding"]["deviceQECurveName"])
    plan=dict(schema="BKL046_DECAM_DRAFT_INPUTS_V1",descriptorSha256=descriptor_pin,
              operation=descriptor["operation"],fields=fields,fieldOrder=descriptor["fieldsInOrder"],
              mars=dict(path=MARS.as_posix(),byteLength=mars["byteLength"],sha256=mars["sha256"]),
              databaseTableCandidate=[[True,MARS.as_posix()]],databaseTableNativeVerified=False,
              referenceModel=descriptor["referenceModel"],gaiaPaths=opened["gaiaPaths"],isolatedSlot=221,
              settingsSha256=settings_pin,configuredGaiaSha256=opened["configuredGaiaSha256"],
              candidateLibrarySha256="79e2c74eda7dd1aad5b1ed799eae7c6e0d4b7b624f52eddd5eff773bb4b2a38b",
              reviewed=False,admissionRequested=False)
    return plan,inputs

if __name__=="__main__":
    plan,inputs=prepare()
    out=Path(sys.argv[1])
    with (out/"piano-candidato.json").open("xb") as f: f.write(canonical(plan)+b"\n")
    ASSETS.mkdir()
    for name,value in inputs.items():
        path=ASSETS/name
        with path.open("xb") as f: f.write(value)
        require(sha256(path.read_bytes()).digest()==sha256(value).digest(),"DECam staged FITS readback")
    print(json.dumps(dict(fits=len(inputs),sentinels=10,planSha256=sha256(canonical(plan)+b"\n").hexdigest(),
                          databaseTableRows=len(plan["databaseTableCandidate"]),nativePixInsight=False)))