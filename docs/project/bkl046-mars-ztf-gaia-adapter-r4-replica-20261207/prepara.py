"""Exercise the actual Gaia receipt adapter inside the isolated R4 replica."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys

O = Path("O:/")
BASE = O/"BKL046-MARS-ZTF-Orion-Gaia-Replica-R4-20261207"
ADAPTER = O/"BKL046-MARS-ZTF-Gaia-Adaptateur-20261207/gaia_attestation.py"
GEOMETRY = O/"BKL046-MARS-ZTF-Gaia-Custodia-v5-20261207/candidata/geometria-coni.json"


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
    read(BASE/"prepara.py", "12008ec13ddc65a8c35e9aee6f53b5dd1b0884dcea9c8ce1375cf1dee54539b7")
    adapter_pin = "146b8ead9b48d5486f706cc4e2fd465ba9591356d9691ba813347b007590b68c"
    adapter = read(ADAPTER, adapter_pin)
    geometry_pin = "16e25c942c6e409cc0b70bfebcd245d1abf5a8133e5c0a5342054c8b94b9c740"
    geometry = read(GEOMETRY, geometry_pin)
    runpy.run_path(str(BASE/"prepara.py"))["assemble"](root)
    source = read(root/"catena.py", "dae95c4b3219428d2361dd619e2d12348065208fd7e4b170ea20862e305cc889")
    chain = edit(source, [
        ('        captures["gaiaObservation"]=orion["wire"]({"fixture":True,"reservation":scope["reservation"],"spectralBits":8})\n'
         '        roles["gaia"]="gaiaObservation"',
         '''
        geometry=json.loads(read(FIXTURE_FILES/"gaia-coni.json","GEOMETRY_PIN"))["offlineSearchFootprints"]
        cone_ids=[cone["id"] for field in ("Orion","M20") for cone in geometry[field]["cones"]]
        catalog="u:/coordinatore-r4-bkl046/gaia-dr3-sp-pixinsight-small-1.0.0"
        paths=[f"{catalog}/gdr3sp-1.0.0-s-{index:02}.xpsd" for index in range(1,5)]
        profile=dict(paths=paths,grid=[336,2,343],spectrumBits=8)
        subject="8a623acba18e66d871d2691283ef4d70c71a424dfff0c42b1fae21c7556fd6e9"
        evidence=orion["wire"]({k:v for k,v in binding.items() if k!="field"} | {
            "schema":"BKL046_ZTF_GAIA_OBSERVATION_V1","subjectSha256":subject,
            "before":profile,"after":profile,
            "cones":[dict(id=entry,sourceCount=1,withFiniteSpectrum=1) for entry in cone_ids],
        })'''.strip("\n").replace("GEOMETRY_PIN", geometry_pin)),
        ('        gaussian_identity=pins["gaiaObservation"][3]\n'
         '        declared["gaia"]["objectId"]=f"ntfs:{gaussian_identity[0]:016x}:{gaussian_identity[1]:032x}"',
         '        declared["gaia"]=dict(byteLength=len(evidence),sha256=sha(evidence))'),
        ('            def get(slot,name):',
         '''
            namespace=compile_source(read(FIXTURE_FILES/"gaia_attestation.py","ADAPTER_PIN"),"gaia-attestation",())
            gaia_slot={**scope,"field":"Orion","invocation":"orion-fixture"}
            def bind_created(slot,role,identity):
                if slot!=gaia_slot or role!="gaiaObservation" or role in pins:
                    raise ValueError("GAIA_ADAPTER_SCOPE")
                pins[role]=(root/"stage-1-gaia-observation.json",len(evidence),sha(evidence),identity)
            gaia=namespace["capture_observation"](evidence,root=root,slot=gaia_slot,
                subject_sha256=subject,descriptor_sha256=binding["descriptorSha256"],nonce=binding["nonce"],
                paths=paths,cone_ids=cone_ids,owner=keeper,safe_path=safe,
                assert_live=lambda slot:slot==gaia_slot and same_peer(binding),
                stat_identity=cust["stat_identity"],bind_created=bind_created)
            if any(gaia["capture"][key]!=value for key,value in declared["gaia"].items()):
                raise ValueError("GAIA_ADAPTER_PIN_DIFFERS")
            declared["gaia"]=gaia["capture"]

            def get(slot,name):'''.strip("\n").replace("ADAPTER_PIN", adapter_pin)),
        ('                get(slot,"gaiaObservation")\n                gaia=keeper.stage_pin(slot,"gaiaObservation")',
         '                gaia=keeper.stage_pin(slot,"gaiaObservation")'),
    ])
    harness_source = read(root/"collauda.py", "488ecde70596a7f249bd214adeccc2a98c55b2553b243c1be67994136d76b0ad")
    harness = edit(harness_source, [(f'CHAIN_PIN="{pin(source)}"', f'CHAIN_PIN="{pin(chain)}"')])
    for name,value in {"catena.py":chain,"collauda.py":harness,"gaia_attestation.py":adapter,"gaia-coni.json":geometry}.items():
        (root/name).write_bytes(value)


if __name__ == "__main__":
    assemble(Path(sys.argv[1]))
