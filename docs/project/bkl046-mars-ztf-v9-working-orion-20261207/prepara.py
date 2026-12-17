from hashlib import sha256
from pathlib import Path

here=Path(__file__).parent
O=Path("O:/")
parent=O/"BKL046-MARS-ZTF-V9-Trattamento-Orion-20261207"
mars=O/"BKL046-MARS-ZTF-V9-Supervisore-MARS-20261207"


def load(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw.decode().replace("\r\n","\n")


def write(name,raw):
    (here/name).write_bytes(raw.encode())


write("pixel_orion.js",load(O/"BKL046-MARS-ZTF-V9-Pixel-Orion-20261207/pixel_orion.js",
    "ab07341b80fc1fec7ac85d90b91e9d89f576e9e78033ed45e8a7a382292e4f80"))
write("custodia_ztf.py",load(parent/"custodia_ztf.py","a6815ada197a84446c17dd53eeeeFB857511140e59ddd336be0934cb31c87161".lower()))
write("canale_scientifico.py",load(mars/"canale_scientifico.py","5a275ae315f88928e59d58aac2fe1e7ea94842acd57474d1808fd8d000cb7a97"))
transport=load(mars/"trasporto_scientifico.js","ec5f2f74cb4df26fb0fb1f55f039098338353b566411b73d0d66ed1d69c7d731").replace('["SPFC","MARS"]','["SPFC","MARS","ORION"]')
write("trasporto_scientifico.js",transport)
owner=load(parent/"trattamento_orion.py","c3fd5c81861b39007e543f6384812855b26996dd9050b35ff21b8d17c491075f")
owner += '''
    def confirm_saved(self,proof):
        self._guard()
        need(self._state=="VERIFIED" and self._owner.stage_pin(self._slot,"treatedImage")==proof["artifact"],
             "ZTF_ORION_TREATMENT_OUTPUT_DRIFT")
        return proof
'''
write("trattamento_orion.py",owner)
