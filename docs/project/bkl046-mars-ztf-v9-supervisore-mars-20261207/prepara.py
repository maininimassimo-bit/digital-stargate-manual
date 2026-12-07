from hashlib import sha256
from pathlib import Path
from textwrap import dedent

O=Path("O:/")
root=Path(__file__).parent
spfc=O/"BKL046-MARS-ZTF-V9-Supervisore-SPFC-20261207"
mars=O/"BKL046-MARS-ZTF-V9-Hook-MARS-20261207"


def load(path,pin):
    content=path.read_bytes()
    if sha256(content).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return content.decode().replace("\r\n","\n")


def write(name,data):
    (root/name).write_bytes(data.encode())


source=load(spfc/"spfc_supervisore.py","fbcb6e5c663efb55dc41ee46fd602be7ea138accc49e3df9adacfe3c9789be3f")
pre=source[:source.index("class SpfcSupervisor:")]
body=source[source.index("        deadline=monotonic()+self._live_seconds"):source.index("    def _dispatch")]
body=dedent(body)
body=body.replace("self._live_seconds","live_seconds").replace("self._scope","scope").replace("self._token","token")
body=body.replace("self._dispatch(","dispatch(").replace('self._state=="VERIFIED"',"completed()")
for label in ("AUTHORITY","TIMEOUT","HEADER","CHUNK","PIN","SCOPE","REPLY","TOO_MANY_REQUESTS"):
    body=body.replace(f'"ZTF_SPFC_SUPERVISOR_{label}"', f'f"ZTF_{{protocol}}_SUPERVISOR_{label}"')
body=body.replace('"BKL046_ZTF_SPFC_REQUEST_V1"','f"BKL046_ZTF_{protocol}_REQUEST_V1"')
body=body.replace('"BKL046_ZTF_SPFC_REPLY_V1"','f"BKL046_ZTF_{protocol}_REPLY_V1"')
write("canale_scientifico.py",pre+'def serve_bound_stage(pipe, *, protocol, scope, token, live_seconds,\n'
      '                      assert_peer_and_admission, dispatch, completed):\n' +
      ''.join(('    '+line if line.strip() else line) for line in body.splitlines(keepends=True)))

js=load(spfc/"spfc_trasporto.js","28ca9fc7ce0278ef2d413fe3b119d44cc289be16a6bfd404102a790802ffc969")
js=js.replace("bindSpfcSupervisorTransport(pin,nonce,field,library,assertLive)",
    "bindScientificSupervisorTransport(pin,nonce,field,library,assertLive,protocol)")
js=js.replace("if(!pin ||", 'if(!["SPFC","MARS"].includes(protocol) || !pin ||')
js=js.replace('"BKL046-ZTF-SPFC:"+field', '"BKL046-ZTF-"+protocol+":"+field')
js=js.replace('"BKL046_ZTF_SPFC_REQUEST_V1"', '("BKL046_ZTF_"+protocol+"_REQUEST_V1")')
js=js.replace('"BKL046_ZTF_SPFC_REPLY_V1"', '("BKL046_ZTF_"+protocol+"_REPLY_V1")')
for label in ("CONFIG","ADMISSION","LENGTH","REPLY"):
    js=js.replace(f'"ZTF_SPFC_TRANSPORT_{label}"',f'("ZTF_"+protocol+"_TRANSPORT_{label}")')
write("trasporto_scientifico.js",js)
write("mars_hooks.js",load(mars/"mars_hooks.js","f153ca50e701d1e2158ef00e8dd08538c5c7f2cb8b0977b384f4ad5601b1edb4"))
custody=load(mars/"mars_custodia.py","e7552a523438bcc974d1e5ec5f511d3b673c2a9690ed82c6116eec7f30d9742e")
custody=custody.replace("    def descriptor(self,claim):",'''    def assert_retained_inputs(self):
        self._guard()

    def assert_fresh_output(self,path):
        self._guard()
        expected=self._root/(self._prefix+"model.xisf")
        need(path==expected.as_posix() and not os.path.lexists(expected),"ZTF_MARS_STAGE_COLLISION")

    def descriptor(self,claim):''')
write("mars_custodia.py",custody)
