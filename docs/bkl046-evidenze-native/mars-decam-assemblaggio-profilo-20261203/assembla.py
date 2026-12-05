"""Render a pinned DECam PJSR candidate, without opening PixInsight."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PureWindowsPath
import re
from zipfile import ZipFile

ARCHIVES={
    "BKL046-MARS-DECam-XISF-integrita-v1":(
        "db315f81f38c53932ba6697e64171694cb1964d590ea360b63dfe5d044f03551",
        ("spfc.js","rileggi-spfc.js","calibra.js")),
    "BKL046-MARS-DECam-MGC-riscontro-v1":(
        "11287da196695e8e1fa334b4d6b09345f4ae0ae87d5b352aad1ec13ef607bb71",
        ("configura-mgc.js","rileggi-modello.js","invoca.js")),
}
MODULES={
    "BKL046-MARS-DECam-produttore-ponte-v347/gaia-guard.js":"0cb252bd4ba3ee67fae63feeb32ebc008b50bf38d50c18e637fbaf780171b5aa",
    "BKL046-MARS-DECam-produttore-ponte-v347/produttore.js":"ebf04522321e754e3d20287153701600856bec151c629f55ba66f090375fdb84",
    "BKL046-MARS-DECam-produttore-ponte-v347/ponte-produttore.js":"e2fd2ff77e483400e372bb69e8b1d32abbd80ffab0b5438da1bea6feff5c0177",
    "BKL046-MARS-DECam-artefatti-PJSR-20261203/artefatti.js":"32cde53f5c48b64db836264a364153f8a16b50ed15ac2a881bd703789d54a952",
    "BKL046-MARS-DECam-ricevute-PJSR-20261203/ricevute.js":"9d9c1d352814c43e70590e0999aa9628321b78b13cf0ddcb0aa136ad229fe385",
    "BKL046-MARS-DECam-profilo-PJSR-20261203/pipe-attestazione.js":"f4fc1270c81150b419247a87dc9abd00a3f561e61f068d098d09e6813f32ad19",
    "BKL046-MARS-DECam-callback-PJSR-20261203/operazioni-native.js":"d3791eb67db6f8a655cc5db454d936a1f5f0487b617faa5b12a31610b836c3ee",
    "BKL046-MARS-DECam-ingresso-runtime-20261203/ingresso.js":"9f33163d28d9bff77177dbf9aab97af023bf9950a1edb47dcfdbc239d2ca4732",
    "BKL046-MARS-DECam-Gaia-ingresso-v1/configura-gaia.js":"b6bbbacb90c4c98796a392c3c4199efd048d28b5a4f08e8e0fef28b052cc9aa1",
    "BKL046-MARS-DECam-profilo-XSPD-20261203/profilo.js":"50c03f438417fa8f8e8cbb3bedc97a461d11c91f84f69ae4f31a174c65318e19",
    "BKL046-MARS-DECam-profilo-Gaia-XSPD-20261203/componi-profilo.js":"a71e8295ea6543d240ae7446e233a3c6e0fbaf2fc1e66ea1ccd1f9c55c92c2f2",
    "BKL046-MARS-DECam-profilo-PJSR-20261203/ingresso-profilo.js":"0b486afbef4908337f6ed7f4dd81b86bad946e8ff351d53a0daa9e42a4fa433b",
}
FIELDS={"Orion":"bc354fee58fc6a7841f01ef3cba34c4452d41678d3262acdf47e856e923548d1",
        "M20":"298d256b6a64455461c318a2a77b184a68db9b660f1eb5565270667326da475f"}
OPERATION="BKL046_MARS_DECAM_REFERENCE_DIAGNOSTIC_001"
DESCRIPTOR="87de96a7244cae86df004de20f01e372c4c9ccc5421d292d11b8cec9c3fe5b32"
IMAGE="76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943"
CATALOG="ac1e1ef999c63e82aa8c2b1630f229e61deb3d704fcd48cff06ad3f828620f19"
HEX=re.compile("[0-9a-f]{64}")
SETTINGS="55c171780d681dc0d0fa22be3b07ce30d022340a682757ce6b536c09e59fa7dd"
GAIA="b93e5311a28d8c48d9e93b34a80a53aeae6d3de8dafda13e83e47977d2302f91"
GAIA_ROOT="U:/coordinatore-r4-bkl046/Gaia-DR3-SP-PixInsight-small-1.0.0/"
UUID=re.compile("[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}")

def require(value,error):
    if not value:
        raise ValueError(error)

def library(read):
    sources={}
    def pinned(name,pin):
        data=read(name)
        require(sha256(data).hexdigest()==pin,"DECAM_V8_SOURCE_PIN:"+name)
        return data
    for folder,(pin,entries) in ARCHIVES.items():
        name=f"{folder}/{folder}.zip"
        with ZipFile(BytesIO(pinned(name,pin))) as archive:
            for entry in entries:
                sources[f"{name}!{entry}"]=archive.read(entry)
    for name,pin in MODULES.items():
        sources[name]=pinned(name,pin)
    parts=[]
    for name,raw in sources.items():
        text=raw.decode("utf-8-sig").replace("\r\n","\n")
        if name=="BKL046-MARS-DECam-ingresso-runtime-20261203/ingresso.js":
            # Keep only the runtime guard. The profile entry owns the startup function.
            text=text.split("\nfunction runDecamPjsrEntry(",1)[0]
        parts.append(text.encode())
    script=b"#engine v8\n"+b"\n\n".join(parts)+b"\n"
    require(script.count(b"function runDecamPjsrEntry(")==1,"DECAM_V8_ENTRY_COUNT")
    require(sum(line.startswith(b"#engine") for line in script.splitlines())==1,"DECAM_V8_ENGINE")
    return script,{name:sha256(raw).hexdigest() for name,raw in sources.items()}

def render_script(read,binding,expected_library_sha256):
    script,sources=library(read)
    require(sha256(script).hexdigest()==expected_library_sha256,"DECAM_V8_LIBRARY_PIN")
    plan=binding["plan"]
    scope=plan["scope"]
    authority=binding["authority"]
    reservation=scope["reservation"]
    require(type(reservation) is str and UUID.fullmatch(reservation) and
            scope["operation"]==OPERATION and authority["operation"]==OPERATION and
            type(scope["session"]) is int and scope["session"]>0 and
            scope["reservation"]==authority["reservation"] and scope["session"]==authority["session"] and
            plan["descriptorSha256"]==DESCRIPTOR,"DECAM_V8_SCOPE")
    profile=binding["profile"]
    settings=profile["settings"]
    settings_raw=json.dumps(settings,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode("ascii")
    gaia_raw=json.dumps(settings["gaiaDr3Sp"],sort_keys=True,ensure_ascii=True,separators=(",",":")).encode("ascii")
    require(profile["settingsSha256"]==SETTINGS and sha256(settings_raw).hexdigest()==SETTINGS and
            profile["configuredGaiaSha256"]==GAIA and sha256(gaia_raw).hexdigest()==GAIA and
            profile["reservation"]==reservation and profile["descriptorSha256"]==DESCRIPTOR and
            type(profile["slot"]) is int and profile["slot"]==221 and
            plan["gaiaPaths"]==[GAIA_ROOT+part["name"] for part in settings["gaiaDr3Sp"]],"DECAM_V8_PROFILE")
    directory=binding["directory"]
    p=PureWindowsPath(directory)
    require(p.is_absolute() and p.drive=="O:" and p.name==reservation and
            p.as_posix()+"/"==directory and ".." not in p.parts,"DECAM_V8_DIRECTORY")
    require(re.fullmatch(r"\\\\\.\\pipe\\BKL046-MARS-PIPE-[0-9a-f]{32}",binding["endpoint"]) is not None,
            "DECAM_V8_PIPE")
    require(set(plan["fields"])==set(FIELDS)==set(binding["inputs"]) and
            len({entry["invocation"] for entry in plan["fields"].values()})==2,"DECAM_V8_FIELDS")
    for number,(field,pin) in enumerate(FIELDS.items(),1):
        inputs=binding["inputs"][field]
        stage=plan["fields"][field]
        calibrated=directory+f"stage-{number}-calibrated.xisf"
        model=directory+f"stage-{number}-model.xisf"
        require(inputs["fits"]["sha256"]==pin and inputs["fits"]["byteLength"]==33517440 and
                inputs["binding"]["inputSha256"]==pin and inputs["binding"]["catalogSha256"]==CATALOG and
                inputs["binding"]["pixInsightSha256"]==IMAGE and
                stage["spfc"]["inputFits"]==inputs["fits"]["path"] and
                stage["spfc"]["inputFitsSha256"]==pin and stage["spfc"]["outputXisf"]==calibrated and
                stage["mgc"]["inputXisf"]==calibrated and stage["mgc"]["outputXisf"]==model,"DECAM_V8_FIELD_PIN")
    encoded=json.dumps(binding,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode("ascii")
    payload=script+b"\nrunDecamPjsrEntry("+encoded+b");\n"
    return payload,{"librarySha256":expected_library_sha256,"sources":sources,
                    "bindingSha256":sha256(encoded).hexdigest(),"startupSha256":sha256(payload).hexdigest()}