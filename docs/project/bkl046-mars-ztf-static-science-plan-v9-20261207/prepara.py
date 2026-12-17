"""Freeze real R2 FITS fields and distinguish graphical qualification from science."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

O=Path("O:/")
sys.path.insert(0,str(O/"BKL046-ACS-WFC-runtime-7.2.0"))
from astropy.io import fits
from astropy.wcs import WCS

REFERENCE="f91aa4e7ddeef5c10cc1aabbf1808cef700bc62fc811c75ee5a7523e532a1725"
ENCODING="41ec073f4050587a5e672f06771329ab8434ff9e9b368f9bbb6b0a00c0ebbe4e"
REVIEW="3480b5414577dac4cf79985cfa6bdcd12b5f1ada832b4ebfd94a3c52d5367a10"
OLD_LAUNCHER="e0fdf623ef0a3258ea1b557159f77325367543b4e7dfd97b5b7d1e56c1995721"
SCIENCE="BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC"
QUALIFICATION="BKL046_MARS_UI_QUALIFICATION_DSG_SHARED_1719_001"


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def read(path,pin):
    raw=path.read_bytes()
    need(digest(raw)==pin,f"SOURCE_PIN:{path.name}")
    return raw


def verify_field(raw, reference):
    need(digest(raw)==reference["input"]["sha256"] and len(raw)==reference["input"]["byteLength"],"FITS_PIN")
    with fits.open(BytesIO(raw),memmap=False) as images:
        need(len(images)==1 and images[0].header["BITPIX"]==-32,"FITS_ENCODING")
        img=images[0]
        need(img.data.shape==(reference["height"],reference["width"]) and
             reference["referenceFrame"]=="ICRS","FITS_GEOMETRY")
        wcs=WCS(img.header).celestial
        sentinels=reference["sentinels"]
        need(len(sentinels)==5 and len({(row[0],row[1]) for row in sentinels})==5,"FITS_SENTINELS")
        for x,y,value,ra,dec in sentinels:
            need(float(img.data[y,x])==value,"FITS_PIXEL_SENTINEL")
            measured=wcs.pixel_to_world_values(x,y)
            need(abs(float(measured[0])-ra)<1e-10 and abs(float(measured[1])-dec)<1e-10,"FITS_SKY_SENTINEL")


def bind_scope(candidate, observed_operation):
    need(candidate["operation"]==SCIENCE and observed_operation==SCIENCE,"DISTINCT_LAUNCH_OPERATION")
    need(candidate["nativeLaunchAuthority"] is False,"UNEXPECTED_EXECUTION_AUTHORITY")


def encode(value):
    return (json.dumps(value,ensure_ascii=False,allow_nan=False,sort_keys=True,indent=2)+"\n").encode()


def main(output):
    folder=O/"BKL046-MARS-ZTF-Ingresso-Soggetto-v9-20261207/candidata"
    encoded=O/"BKL046-MARS-ZTF-ingressi-codificati-20261204-r2"
    evidence=json.loads(read(folder/"riferimento-orientamento.json",REFERENCE))
    record=json.loads(read(encoded/"riscontro.json",ENCODING))
    review=json.loads(read(O/"BKL046-MARS-ZTF-Dossier-Lancio-v9-20261207/dossier/manifest.json",REVIEW))
    historical=read(O/"BKL046-MARS-v13-Launcher-Chiusura-Firmata-20261206/operativo.cjs",OLD_LAUNCHER)
    need(historical.count(QUALIFICATION.encode())==1 and SCIENCE.encode() not in historical and
         review["operation"]==SCIENCE and review["launcherComplete"] is False,"LAUNCH_SCOPE")
    need(evidence["encodingStudyReceiptSha256"]==ENCODING and
         record["dnAtEncodedZero"]==-1024 and record["dnPerEncodedUnit"]==131072,"ENCODING_MAP")
    fields={}
    samples={}
    for field in ("Orion","M20"):
        ref=evidence["fields"][field]
        need(ref["input"]==record["fields"][field]["output"],"FIELD_REFERENCE_PIN")
        path=encoded/ref["input"]["name"]
        raw=read(path,ref["input"]["sha256"])
        verify_field(raw,ref)
        samples[field]=(raw,ref)
        fields[field]=dict(inputFits=path.as_posix(),inputFitsSha256=ref["input"]["sha256"],
                           reference=ref,grayFilterName="BKL046 ZTF r SVO Relative v1",
                           deviceQECurveName="Ideal QE curve")
    plan=dict(schema="BKL046_MARS_ZTF_V9_STATIC_SCIENCE_INPUTS_V1",operation=SCIENCE,
        subjectSha256=review["subjectSha256"],entrySha256=review["pjsrEntrySha256"],
        host="DSG-SHARED",nativeLaunchAuthority=False,reviewManifestSha256=REVIEW,
        encoding=dict(dnAtEncodedZero=-1024,dnPerEncodedUnit=131072),
        separateDesktopQualification=dict(operation=QUALIFICATION,sourceSha256=OLD_LAUNCHER,
                                          cannotAuthorizeScience=True),
        fields=fields,
        unresolvedNativeBinding=["Reservation and request of the science operation issued by R4",
             "Approved native orientation for each field from the installed build",
             "Two distinct scoped endpoints, per-field invocation and new outputs in the retained directory",
             "Exact signed launcher review and operator grant for this subject"],
        admissionRequested=False,scientificClosures=0)
    bind_scope(plan,SCIENCE)
    raw,ref=samples["Orion"]
    changed=raw[:-1]+bytes([raw[-1]^1])
    sentinel=ref["sentinels"][0]
    negative={
        "changedFits":(lambda:verify_field(changed,ref),"FITS_PIN"),
        "wrongSky":(lambda:verify_field(raw,{**ref,"sentinels":[[*sentinel[:3],sentinel[3]+0.01,sentinel[4]]]+ref["sentinels"][1:]}),
                    "FITS_SKY_SENTINEL"),
        "qualificationSubstitution":(lambda:bind_scope(plan,QUALIFICATION),"DISTINCT_LAUNCH_OPERATION"),
    }
    outcomes={}
    for key,(action,reason) in negative.items():
        try:
            action()
        except ValueError as exc:
            need(str(exc)==reason,"UNEXPECTED_REFUSAL")
            outcomes[key]=reason
        else:
            raise ValueError("FAILED_CONTROL:"+key)
    output.mkdir()
    result=dict(fieldsVerified=2,encodedBytes=sum(item[1]["input"]["byteLength"] for item in samples.values()),
                pixelAndWcsSentinels=10,negativeControls=outcomes,nativeOrientationObserved=False,
                nativeLaunchAuthority=False,scientificClosures=0)
    for name,value in (("piano-statico.json",plan),("riscontro.json",result)):
        with (output/name).open("xb") as writer:
            writer.write(encode(value))
    print(json.dumps(result,sort_keys=True))


if __name__=="__main__":
    main(Path(sys.argv[1]))
