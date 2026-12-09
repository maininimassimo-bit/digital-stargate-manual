"""Compile the pinned orientation entry and bind its exact inputs and pipe endpoints."""
from hashlib import sha256
from pathlib import Path

from conferma import PIPE_PREFIX,require,wire
from ricevuta_orientamento import endpoint_for
from verifica import FIELDS,OPERATION,frames

HERE=Path(__file__).parent
PINS = {'ammissione.js': 'fba474d2d8ca46ac28713f0401ab1b9c61edab1f30c29350685ab35f8c74688f', 'host_nativo.js': 'ddfc4410fd81089257750d5deeff62733b94e66d503b6a6ec0a8653848844293', 'profilo_nativo.js': 'c73b88d8b938809f746d4cea02a010ac606860c1a1649ac0f7c96d9ed17eee60', 'sonda-orientamento.js': 'c2af9a8c0e8c87fd306510e9f34f48b568b5931e1b62412a397d94c511e9e223', 'ponte_ricevuta.js': '1bdb855b7dfa30f20c3e96ae91b75b08bedeeded4258611bd14273ed1631cbce'}


def assemble(*,scope,nonce,live_pin,native_profile):
    pin="BKL046-ZTF-LIVE-R4:"+nonce
    require(scope["operation"]==OPERATION and set(scope)=={"operation","request","reservation","session","subjectSha256"} and
            live_pin["endpoint"]==PIPE_PREFIX+sha256(pin.encode("ascii")).hexdigest()[:32] and
            native_profile["reservation"]==scope["reservation"],"ZTF_ORIENTATION_ASSEMBLY_SCOPE")
    root=frames()
    plan=dict(reservation=scope["reservation"],subjectSha256=scope["subjectSha256"],
        fields={field:dict(path=root[field]["inputFits"],reference=root[field]["reference"]) for field in FIELDS})
    sources=[]
    for name,pin in PINS.items():
        raw=(HERE/name).read_bytes()
        require(sha256(raw).hexdigest()==pin and 0<len(raw)<=256*1024,"ZTF_ORIENTATION_ASSEMBLY_PIN")
        if name=="host_nativo.js":
            raw,marker,_=raw.partition(b"function makeBkl046ZtfNativeHost")
            require(bool(marker),"ZTF_ORIENTATION_ASSEMBLY_NATIVE_PIPE")
        sources.append(raw)
    config=dict(scope=scope,liveAdmission=live_pin,nativeProfile=native_profile,nonce=nonce,
                receiptEndpoint=endpoint_for(nonce),plan=plan)
    require(config["receiptEndpoint"]!=live_pin["endpoint"],"ZTF_ORIENTATION_ASSEMBLY_ALIAS")
    script=b"#engine ECMA6\n(function(){\n"+b"\n;\n".join(sources)+b"\nexecuteReviewedOrientation("+wire(config)+b");\n})();\n"
    require(len(script)<=256*1024,"ZTF_ORIENTATION_ASSEMBLY_SIZE")
    return script,sha256(script).hexdigest()
