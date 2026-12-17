"""Join the Orion V2 Gaia receipt to the existing isolated R4 replica."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys

O = Path("O:/")
OLD = O/"BKL046-MARS-ZTF-Lettura-Esito-R4-Replica-20261207"
V6 = O/"BKL046-MARS-ZTF-Orion-Ricevuta-Gaia-v6-20261207/candidata"
ORION = O/"BKL046-MARS-ZTF-ricevuta-Orion-20261204"
M20 = O/"BKL046-MARS-ZTF-consenso-M20-20261204"


def pin(raw):
    return sha256(raw).hexdigest()


def read(path, expected):
    value = path.read_bytes()
    if pin(value) != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return value


def once(data, before, after):
    if data.count(before) != 1:
        raise ValueError(f"Anchor differs: {before!r}")
    return data.replace(before, after)


def edit(raw, replacements):
    text = raw.decode().replace("\r\n","\n")
    for before, after in replacements:
        text = once(text, before, after)
    return text.encode()


def assemble(root):
    read(OLD/"prepara.py", "44501f4a0319d1a58ec9ecd438c2bd24735a3e9b2f5e3eea1c5f7abffd7b4375")
    read(OLD/"review_replica.py", "4d431bd3decdaeaeF3f688eba5c52951a8400d1cdd0da49c78d2301596d46b2a".lower())
    runpy.run_path(str(OLD/"prepara.py"))["main"](root)
    parent = edit(read(V6/"padre.py", "6e14874826964a03c0e68526e9db58adee8a51e0b43dc02a87a733b76e685741"),
                  [('        self.accepted = True', '        self.proof_sha256 = digest(payload)\n        self.accepted = True')])
    bundle = read(V6/"bundle-pjsr.js", "6cef69a1bf4179ea54807d35599328cb0f8c14dd771792d69f663fd181db67f4").decode()
    first = bundle.index("function ztfCanonical(")
    last = bundle.index('if (typeof module !== "undefined" && module.exports)', first)
    client_library = (bundle[first:last]+"\nmodule.exports={bindZtfOrionPublication};\n").encode()
    continuation = read(M20/"consenso.py", "e71e95ee975cb99bbb1eb3f9dc8ccdfea05e6331bf2f07c59657993f5f8bf032").decode()
    first = continuation.index("        claim = {**orion.binding,")
    last = continuation.index("        scope = {**orion.binding,", first)
    continuation = continuation[:first]+continuation[last:]
    continuation = once(continuation, '"orionProofSha256":digest(proof)',
                        '"orionProofSha256":orion.proof_sha256').encode()
    source = (root/"catena.py").read_bytes()
    chain = edit(source, [
        ('    source,pin=PINS[name]', f'''
    local = {{"orion":("padre-v2.py","{pin(parent)}"), "consent":("consenso-v2.py","{pin(continuation)}")}}
    if name in local:
        source,pin=local[name]
        return compile_source(read(FIXTURE_FILES/source,pin),name,args)
    source,pin=PINS[name]'''.strip("\n")),
        ('        pins={}', '''
        captures["gaiaObservation"]=orion["wire"]({"fixture":True,"reservation":scope["reservation"],"spectralBits":8})
        roles["gaia"]="gaiaObservation"
        pins={}'''.strip("\n")),
        ('field="Orion" if name in images else "M20"', 'field="Orion" if name in images or name=="gaiaObservation" else "M20"'),
        ('        terminal_pins={', '''
        gaussian_identity=pins["gaiaObservation"][3]
        declared["gaia"]["objectId"]=f"ntfs:{gaussian_identity[0]:016x}:{gaussian_identity[1]:032x}"
        terminal_pins={'''.strip("\n")),
        ('                verification.append(proof)', '''
                get(slot,"gaiaObservation")
                gaia=keeper.stage_pin(slot,"gaiaObservation")
                if mode=="heldGaiaDiffers":
                    gaia={**gaia,"objectId":"ntfs:"+"0"*16+":"+"0"*32}
                proof["gaia"]=gaia
                verification.append(proof)'''.strip("\n")),
        ('"olderSchema":"M20_TERMINAL_CLAIM_SCOPE"}[mode]',
         '"olderSchema":"M20_TERMINAL_CLAIM_SCOPE","oldOrion":"ZTF_ORION_CLAIM_DIFFERS",'
         '"wrongGaia":"ZTF_ORION_CLAIM_DIFFERS","heldGaiaDiffers":"ZTF_ORION_GAIA_CUSTODY_DIFFERS"}[mode]'),
        ('mode not in {"badXisf","orionSpfcMissing"}',
         'mode not in {"badXisf","orionSpfcMissing","oldOrion","wrongGaia","heldGaiaDiffers"}'),
        ('"before":("before.fits",80*1024**2)', '"gaiaObservation":("gaia-observation.json",8192),"before":("before.fits",80*1024**2)'),
        ('        for key in ("receipt","continuation"):', f'''
        (clients/"ricevuta.js").write_bytes(read(FIXTURE_FILES/"ricevuta-v2.js","{pin(client_library)}"))
        for key in ("continuation",):'''.strip("\n")),
        ('"aliasOnWire","heldAlias","olderSchema")}',
         '"aliasOnWire","heldAlias","olderSchema","oldOrion","wrongGaia","heldGaiaDiffers")}'),
    ])
    client = edit((root/"client.cjs").read_bytes(), [
        ('sha256,send:body=>pipe.write(body,"ascii")', '''
        sha256,send(body){
            if (mode==="oldOrion") body=body.replace("_CLAIM_V2","_CLAIM_V1");
            if (mode==="wrongGaia") body=body.replace(artifacts.gaia.sha256,"0".repeat(64));
            pipe.write(body,"ascii");
        }'''.strip("\n")),
    ])
    harness = edit((root/"collauda.py").read_bytes(), [
        (f'CHAIN_PIN="{pin(source)}"', f'CHAIN_PIN="{pin(chain)}"'),
        (f"'client.cjs': '{pin((root/'client.cjs').read_bytes())}'", f"'client.cjs': '{pin(client)}'"),
        ('("olderSchema","olderSchema",False)):', '("olderSchema","olderSchema",False),'
         '("oldOrion","oldOrion",False),("wrongGaia","wrongGaia",False),("heldGaiaDiffers","heldGaiaDiffers",False)):'),
    ])
    for name, value in {"catena.py":chain,"client.cjs":client,"collauda.py":harness,"padre-v2.py":parent,
                        "ricevuta-v2.js":client_library,"consenso-v2.py":continuation}.items():
        (root/name).write_bytes(value)


if __name__ == "__main__":
    assemble(Path(sys.argv[1]))
